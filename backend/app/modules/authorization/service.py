from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import get_effective_permissions
from app.core.exceptions import (
    AuthorizationDeniedException,
    ConflictException,
    ResourceNotFoundException,
)
from app.models.audit import AuditEvent, AuditorAccessHistory, AuditorAssignment
from app.models.authorization import (
    OrganizationMembershipRole,
    OrganizationRole,
    OrganizationRolePermission,
    Permission,
    RoleAssignmentHistory,
)
from app.models.identity import User
from app.models.organizations import OrganizationMembership
from app.modules.authorization.catalog import (
    ADMINISTRATOR_PERMISSION_KEYS,
    PERMISSION_CATALOG,
    PERMISSIONS_BY_KEY,
    SYSTEM_ROLE_TEMPLATES,
)
from app.schemas.authorization import (
    AuditorAssignmentCreateRequest,
    MembershipRolesRequest,
    RoleCreateRequest,
    RolePermissionsRequest,
    RoleUpdateRequest,
)


async def initialize_organization_authorization(
    db: AsyncSession,
    organization_id: UUID,
) -> OrganizationRole:
    permissions = (
        await db.scalars(
            select(Permission).where(
                Permission.organization_id == organization_id,
                Permission.key.in_(PERMISSIONS_BY_KEY),
            )
        )
    ).all()
    permissions_by_key = {permission.key: permission for permission in permissions}
    for definition in PERMISSION_CATALOG:
        if definition.key not in permissions_by_key:
            permission = Permission(
                organization_id=organization_id,
                key=definition.key,
                category=definition.domain,
                description=definition.description,
                status="active",
            )
            db.add(permission)
            permissions_by_key[definition.key] = permission
    await db.flush()

    roles = (
        await db.scalars(
            select(OrganizationRole).where(
                OrganizationRole.organization_id == organization_id,
                OrganizationRole.name.in_(
                    [name for name, _ in SYSTEM_ROLE_TEMPLATES]
                ),
            )
        )
    ).all()
    roles_by_name = {role.name: role for role in roles}
    for name, description in SYSTEM_ROLE_TEMPLATES:
        if name not in roles_by_name:
            role = OrganizationRole(
                organization_id=organization_id,
                name=name,
                description=description,
                role_type="system",
                status="active",
            )
            db.add(role)
            roles_by_name[name] = role
    await db.flush()

    administrator = roles_by_name["Organization Administrator"]
    assigned_permissions = (
        await db.scalars(
            select(OrganizationRolePermission.permission_id).where(
                OrganizationRolePermission.organization_id == organization_id,
                OrganizationRolePermission.role_id == administrator.id,
            )
        )
    ).all()
    assigned_permission_ids = set(assigned_permissions)
    for key in ADMINISTRATOR_PERMISSION_KEYS:
        permission = permissions_by_key[key]
        if permission.id not in assigned_permission_ids:
            db.add(
                OrganizationRolePermission(
                    organization_id=organization_id,
                    role_id=administrator.id,
                    permission_id=permission.id,
                )
            )
    await db.flush()
    return administrator


async def list_roles(
    db: AsyncSession,
    organization_id: UUID,
) -> list[dict[str, object]]:
    roles = (
        await db.scalars(
            select(OrganizationRole)
            .where(
                OrganizationRole.organization_id == organization_id,
                OrganizationRole.status == "active",
            )
            .order_by(OrganizationRole.name)
        )
    ).all()
    if not roles:
        return []
    grants = (
        await db.execute(
            select(
                OrganizationRolePermission.role_id,
                Permission.key,
            )
            .join(
                Permission,
                (Permission.organization_id == OrganizationRolePermission.organization_id)
                & (Permission.id == OrganizationRolePermission.permission_id),
            )
            .where(
                OrganizationRolePermission.organization_id == organization_id,
                Permission.status == "active",
                Permission.key.in_(PERMISSIONS_BY_KEY),
            )
        )
    ).all()
    permissions_by_role: dict[UUID, list[str]] = {}
    for role_id, permission_key in grants:
        permissions_by_role.setdefault(role_id, []).append(permission_key)
    return [
        {
            "id": str(role.id),
            "name": role.name,
            "description": role.description,
            "role_type": role.role_type,
            "permissions": sorted(permissions_by_role.get(role.id, [])),
        }
        for role in roles
    ]


async def list_permission_catalog(
    db: AsyncSession,
    organization_id: UUID,
) -> list[dict[str, str]]:
    stored_permissions = (
        await db.scalars(
            select(Permission).where(
                Permission.organization_id == organization_id,
                Permission.status == "active",
                Permission.key.in_(PERMISSIONS_BY_KEY),
            )
        )
    ).all()
    stored_keys = {permission.key for permission in stored_permissions}
    return [
        {
            "key": definition.key,
            "name": definition.name,
            "domain": definition.domain,
            "description": definition.description,
            "scope": "organization",
            "restriction": (
                "Only audit events; no other organization records."
                if definition.key == "audit:read"
                else "Organization membership and active role grants are required."
            ),
        }
        for definition in PERMISSION_CATALOG
        if definition.key in stored_keys
    ]


async def create_custom_role(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    actor_permissions: set[str],
    payload: RoleCreateRequest,
) -> OrganizationRole:
    await _validate_grant_keys(
        db, organization_id, payload.permission_keys, actor_permissions
    )
    existing = await db.scalar(
        select(OrganizationRole.id).where(
            OrganizationRole.organization_id == organization_id,
            func.lower(OrganizationRole.name) == payload.name.casefold(),
        )
    )
    if existing is not None:
        raise ConflictException("A role with this name already exists.")

    role = OrganizationRole(
        organization_id=organization_id,
        name=payload.name,
        description=payload.description,
        role_type="custom",
        status="active",
    )
    db.add(role)
    await db.flush()
    await _replace_role_permissions(
        db, organization_id, role, payload.permission_keys
    )
    await _record_authorization_audit(
        db,
        organization_id,
        actor_id,
        "organization.role.create",
        "organization_role",
        role.id,
        {"role_name": role.name, "permission_keys": sorted(payload.permission_keys)},
    )
    return role


async def update_custom_role(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    role_id: UUID,
    payload: RoleUpdateRequest,
) -> OrganizationRole:
    role = await _get_custom_role(db, organization_id, role_id)
    if payload.name is not None:
        duplicate = await db.scalar(
            select(OrganizationRole.id).where(
                OrganizationRole.organization_id == organization_id,
                OrganizationRole.id != role_id,
                func.lower(OrganizationRole.name) == payload.name.casefold(),
            )
        )
        if duplicate is not None:
            raise ConflictException("A role with this name already exists.")
        role.name = payload.name
    if "description" in payload.model_fields_set:
        role.description = payload.description
    await _record_authorization_audit(
        db,
        organization_id,
        actor_id,
        "organization.role.update",
        "organization_role",
        role.id,
        {"role_name": role.name},
    )
    return role


async def replace_custom_role_permissions(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    actor_permissions: set[str],
    role_id: UUID,
    payload: RolePermissionsRequest,
) -> OrganizationRole:
    role = await _get_custom_role(db, organization_id, role_id)
    await _validate_grant_keys(
        db, organization_id, payload.permission_keys, actor_permissions
    )
    await _replace_role_permissions(
        db, organization_id, role, payload.permission_keys
    )
    await _record_authorization_audit(
        db,
        organization_id,
        actor_id,
        "organization.role.permissions.update",
        "organization_role",
        role.id,
        {"permission_keys": sorted(payload.permission_keys)},
    )
    return role


async def replace_membership_roles(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    actor_permissions: set[str],
    membership_id: UUID,
    payload: MembershipRolesRequest,
) -> list[dict[str, str]]:
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.id == membership_id,
            OrganizationMembership.status == "active",
        )
    )
    if membership is None:
        raise ResourceNotFoundException()
    if membership.user_id == actor_id:
        raise AuthorizationDeniedException()

    roles = (
        await db.scalars(
            select(OrganizationRole).where(
                OrganizationRole.organization_id == organization_id,
                OrganizationRole.id.in_(payload.role_ids),
                OrganizationRole.status == "active",
            )
        )
    ).all() if payload.role_ids else []
    roles_by_id = {role.id: role for role in roles}
    if set(payload.role_ids) != set(roles_by_id):
        raise ResourceNotFoundException()

    for role_id in payload.role_ids:
        role_permissions = await db.scalars(
            select(Permission.key)
            .join(
                OrganizationRolePermission,
                (OrganizationRolePermission.organization_id == Permission.organization_id)
                & (OrganizationRolePermission.permission_id == Permission.id),
            )
            .where(
                OrganizationRolePermission.organization_id == organization_id,
                OrganizationRolePermission.role_id == role_id,
                Permission.status == "active",
                Permission.key.in_(PERMISSIONS_BY_KEY),
            )
        )
        if not set(role_permissions.all()).issubset(actor_permissions):
            raise AuthorizationDeniedException()

    existing = (
        await db.scalars(
            select(OrganizationMembershipRole).where(
                OrganizationMembershipRole.organization_id == organization_id,
                OrganizationMembershipRole.membership_id == membership.id,
            )
        )
    ).all()
    current_by_role = {
        assignment.role_id: assignment
        for assignment in existing
        if assignment.status == "active"
    }
    requested_ids = set(payload.role_ids)
    now = datetime.now(UTC)

    for role_id, assignment in current_by_role.items():
        if role_id not in requested_ids:
            assignment.status = "revoked"
            assignment.revoked_at = now
            db.add(
                RoleAssignmentHistory(
                    organization_id=organization_id,
                    membership_id=membership.id,
                    role_id=role_id,
                    action="revoked",
                    changed_by=actor_id,
                )
            )

    for role_id in requested_ids - set(current_by_role):
        existing_assignment = next(
            (item for item in existing if item.role_id == role_id), None
        )
        if existing_assignment is None:
            existing_assignment = OrganizationMembershipRole(
                organization_id=organization_id,
                membership_id=membership.id,
                role_id=role_id,
                status="active",
            )
            db.add(existing_assignment)
        else:
            existing_assignment.status = "active"
            existing_assignment.revoked_at = None
        db.add(
            RoleAssignmentHistory(
                organization_id=organization_id,
                membership_id=membership.id,
                role_id=role_id,
                action="assigned",
                changed_by=actor_id,
            )
        )

    await _record_authorization_audit(
        db,
        organization_id,
        actor_id,
        "organization.membership.roles.replace",
        "organization_membership",
        membership.id,
        {
            "affected_user_id": str(membership.user_id),
            "role_ids": sorted(str(role_id) for role_id in requested_ids),
        },
    )
    return [
        {"id": str(role_id), "name": roles_by_id[role_id].name}
        for role_id in payload.role_ids
    ]


async def list_membership_permissions(
    db: AsyncSession,
    organization_id: UUID,
    membership_id: UUID,
) -> list[str]:
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.id == membership_id,
            OrganizationMembership.status == "active",
        )
    )
    if membership is None:
        raise ResourceNotFoundException()
    return sorted(
        await get_effective_permissions(
            db, organization_id, membership.user_id
        )
    )


async def create_auditor_assignment(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    payload: AuditorAssignmentCreateRequest,
) -> AuditorAssignment:
    now = datetime.now(UTC)
    if payload.expires_at is not None:
        if payload.expires_at.tzinfo is None or payload.expires_at.utcoffset() is None:
            raise ConflictException("Auditor expiry must include a timezone.")
        if payload.expires_at <= now:
            raise ConflictException("Auditor expiry must be in the future.")

    user = await db.scalar(
        select(User).where(
            User.id == payload.user_id,
            User.is_active.is_(True),
            User.status == "active",
        )
    )
    if user is None:
        raise ResourceNotFoundException()

    current_assignment = await db.scalar(
        select(AuditorAssignment.id)
        .where(
            AuditorAssignment.organization_id == organization_id,
            AuditorAssignment.user_id == payload.user_id,
            AuditorAssignment.status == "active",
            AuditorAssignment.revoked_at.is_(None),
            or_(
                AuditorAssignment.expires_at.is_(None),
                AuditorAssignment.expires_at > now,
            ),
        )
        .limit(1)
    )
    if current_assignment is not None:
        raise ConflictException("The user already has active auditor access.")

    assignment = AuditorAssignment(
        organization_id=organization_id,
        user_id=payload.user_id,
        assignment_type=payload.assignment_type,
        status="active",
        starts_at=now,
        expires_at=(
            payload.expires_at.astimezone(UTC)
            if payload.expires_at is not None
            else None
        ),
    )
    db.add(assignment)
    await db.flush()
    db.add(
        AuditorAccessHistory(
            organization_id=organization_id,
            auditor_assignment_id=assignment.id,
            action="assigned",
            changed_by=actor_id,
        )
    )
    await _record_authorization_audit(
        db,
        organization_id,
        actor_id,
        "organization.auditor.assign",
        "auditor_assignment",
        assignment.id,
        {
            "affected_user_id": str(payload.user_id),
            "assignment_type": payload.assignment_type,
            "expires_at": (
                assignment.expires_at.isoformat()
                if assignment.expires_at is not None
                else None
            ),
        },
    )
    return assignment


async def revoke_auditor_assignment(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    assignment_id: UUID,
) -> AuditorAssignment:
    assignment = await db.scalar(
        select(AuditorAssignment).where(
            AuditorAssignment.organization_id == organization_id,
            AuditorAssignment.id == assignment_id,
            AuditorAssignment.status == "active",
            AuditorAssignment.revoked_at.is_(None),
        )
    )
    if assignment is None:
        raise ResourceNotFoundException()
    assignment.status = "revoked"
    assignment.revoked_at = datetime.now(UTC)
    db.add(
        AuditorAccessHistory(
            organization_id=organization_id,
            auditor_assignment_id=assignment.id,
            action="revoked",
            changed_by=actor_id,
        )
    )
    await _record_authorization_audit(
        db,
        organization_id,
        actor_id,
        "organization.auditor.revoke",
        "auditor_assignment",
        assignment.id,
        {"affected_user_id": str(assignment.user_id)},
    )
    return assignment


async def _get_custom_role(
    db: AsyncSession,
    organization_id: UUID,
    role_id: UUID,
) -> OrganizationRole:
    role = await db.scalar(
        select(OrganizationRole).where(
            OrganizationRole.organization_id == organization_id,
            OrganizationRole.id == role_id,
            OrganizationRole.status == "active",
        )
    )
    if role is None:
        raise ResourceNotFoundException()
    if role.role_type != "custom":
        raise AuthorizationDeniedException()
    return role


async def _validate_grant_keys(
    db: AsyncSession,
    organization_id: UUID,
    permission_keys: list[str],
    actor_permissions: set[str],
) -> list[Permission]:
    if not set(permission_keys).issubset(PERMISSIONS_BY_KEY):
        raise ResourceNotFoundException()
    permissions = (
        await db.scalars(
            select(Permission).where(
                Permission.organization_id == organization_id,
                Permission.key.in_(permission_keys),
                Permission.status == "active",
                Permission.key.in_(PERMISSIONS_BY_KEY),
            )
        )
    ).all() if permission_keys else []
    if {permission.key for permission in permissions} != set(permission_keys):
        raise ResourceNotFoundException()
    if not set(permission_keys).issubset(actor_permissions):
        raise AuthorizationDeniedException()
    return list(permissions)


async def _replace_role_permissions(
    db: AsyncSession,
    organization_id: UUID,
    role: OrganizationRole,
    permission_keys: list[str],
) -> None:
    if not set(permission_keys).issubset(PERMISSIONS_BY_KEY):
        raise ResourceNotFoundException()
    permissions = (
        await db.scalars(
            select(Permission).where(
                Permission.organization_id == organization_id,
                Permission.key.in_(permission_keys),
                Permission.status == "active",
                Permission.key.in_(PERMISSIONS_BY_KEY),
            )
        )
    ).all() if permission_keys else []
    if {permission.key for permission in permissions} != set(permission_keys):
        raise ResourceNotFoundException()

    existing = (
        await db.scalars(
            select(OrganizationRolePermission).where(
                OrganizationRolePermission.organization_id == organization_id,
                OrganizationRolePermission.role_id == role.id,
            )
        )
    ).all()
    by_permission_id = {grant.permission_id: grant for grant in existing}
    requested_permission_ids = {permission.id for permission in permissions}
    for permission_id, grant in by_permission_id.items():
        if permission_id not in requested_permission_ids:
            await db.delete(grant)
    for permission in permissions:
        if permission.id not in by_permission_id:
            db.add(
                OrganizationRolePermission(
                    organization_id=organization_id,
                    role_id=role.id,
                    permission_id=permission.id,
                )
            )
    await db.flush()


async def _record_authorization_audit(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    action: str,
    resource_type: str,
    resource_id: UUID,
    metadata: dict[str, object],
) -> None:
    db.add(
        AuditEvent(
            organization_id=organization_id,
            actor_user_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome="success",
            metadata_=metadata,
        )
    )
