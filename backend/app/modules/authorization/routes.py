from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import get_effective_permissions, require_permission
from app.core.dependencies import get_current_account, get_current_session
from app.core.organization_dependencies import get_organization_context
from app.db.session import get_db
from app.models.audit import AuditorAssignment
from app.models.authorization import OrganizationRole
from app.models.identity import User
from app.models.organizations import Organization
from app.modules.authorization import service
from app.schemas.authorization import (
    AuditorAssignmentCreateRequest,
    MembershipRolesRequest,
    RoleCreateRequest,
    RolePermissionsRequest,
    RoleUpdateRequest,
)

router = APIRouter(tags=["Authorization"])


def _role_response(
    role: OrganizationRole,
    permission_keys: list[str],
) -> dict[str, object]:
    return {
        "id": str(role.id),
        "name": role.name,
        "description": role.description,
        "role_type": role.role_type,
        "permissions": sorted(permission_keys),
    }


@router.get("/organizations/{organization_id}/roles")
async def list_organization_roles(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    return {"data": await service.list_roles(db, organization.id)}


@router.post(
    "/organizations/{organization_id}/roles",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_organization_role(
    organization_id: UUID,
    payload: RoleCreateRequest,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    actor_permissions = await get_effective_permissions(
        db, organization.id, account.id
    )
    role = await service.create_custom_role(
        db,
        organization.id,
        account.id,
        actor_permissions,
        payload,
    )
    await db.commit()
    return {"data": _role_response(role, payload.permission_keys)}


@router.patch(
    "/organizations/{organization_id}/roles/{role_id}",
    dependencies=[Depends(get_current_session)],
)
async def update_organization_role(
    organization_id: UUID,
    role_id: UUID,
    payload: RoleUpdateRequest,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    role = await service.update_custom_role(
        db, organization.id, account.id, role_id, payload
    )
    roles = await service.list_roles(db, organization.id)
    role_data = next(item for item in roles if item["id"] == str(role.id))
    await db.commit()
    return {"data": role_data}


@router.put(
    "/organizations/{organization_id}/roles/{role_id}/permissions",
    dependencies=[Depends(get_current_session)],
)
async def replace_organization_role_permissions(
    organization_id: UUID,
    role_id: UUID,
    payload: RolePermissionsRequest,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    actor_permissions = await get_effective_permissions(
        db, organization.id, account.id
    )
    role = await service.replace_custom_role_permissions(
        db,
        organization.id,
        account.id,
        actor_permissions,
        role_id,
        payload,
    )
    await db.commit()
    return {"data": _role_response(role, payload.permission_keys)}


@router.put(
    "/organizations/{organization_id}/memberships/{membership_id}/roles",
    dependencies=[Depends(get_current_session)],
)
async def replace_membership_roles(
    organization_id: UUID,
    membership_id: UUID,
    payload: MembershipRolesRequest,
    organization: Organization = Depends(require_permission("roles:assign")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    actor_permissions = await get_effective_permissions(
        db, organization.id, account.id
    )
    assigned_roles = await service.replace_membership_roles(
        db,
        organization.id,
        account.id,
        actor_permissions,
        membership_id,
        payload,
    )
    await db.commit()
    return {
        "data": {
            "membership_id": str(membership_id),
            "roles": assigned_roles,
        }
    }


@router.get(
    "/organizations/{organization_id}/memberships/{membership_id}/permissions"
)
async def get_membership_effective_permissions(
    organization_id: UUID,
    membership_id: UUID,
    organization: Organization = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    permissions = await service.list_membership_permissions(
        db, organization.id, membership_id
    )
    return {"data": [{"key": permission} for permission in permissions]}


@router.get("/organizations/{organization_id}/permissions")
async def get_current_organization_permissions(
    organization_id: UUID,
    organization: Organization = Depends(get_organization_context),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return {
        "data": [
            {"key": permission}
            for permission in sorted(
                await get_effective_permissions(
                    db, organization.id, account.id
                )
            )
        ]
    }


@router.get("/organizations/{organization_id}/permission-catalog")
async def list_organization_permission_catalog(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    return {
        "data": await service.list_permission_catalog(db, organization.id)
    }


@router.get("/organizations/{organization_id}/auditor-assignments")
async def list_organization_auditor_assignments(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    from sqlalchemy import select

    del organization_id
    assignments = (
        await db.scalars(
            select(AuditorAssignment)
            .where(AuditorAssignment.organization_id == organization.id)
            .order_by(AuditorAssignment.created_at.desc())
        )
    ).all()
    return {
        "data": [
            {
                "id": str(assignment.id),
                "user_id": str(assignment.user_id),
                "assignment_type": assignment.assignment_type,
                "status": (
                    "expired"
                    if assignment.status == "active"
                    and assignment.expires_at is not None
                    and assignment.expires_at <= datetime.now(UTC)
                    else assignment.status
                ),
                "starts_at": assignment.starts_at.isoformat(),
                "expires_at": (
                    assignment.expires_at.isoformat()
                    if assignment.expires_at is not None
                    else None
                ),
                "revoked_at": (
                    assignment.revoked_at.isoformat()
                    if assignment.revoked_at is not None
                    else None
                ),
            }
            for assignment in assignments
        ]
    }


@router.post(
    "/organizations/{organization_id}/auditor-assignments",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_organization_auditor_assignment(
    organization_id: UUID,
    payload: AuditorAssignmentCreateRequest,
    organization: Organization = Depends(
        require_permission("roles:assign", "audit:read")
    ),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    assignment = await service.create_auditor_assignment(
        db, organization.id, account.id, payload
    )
    await db.commit()
    return {
        "data": {
            "id": str(assignment.id),
            "user_id": str(assignment.user_id),
            "assignment_type": assignment.assignment_type,
            "status": assignment.status,
            "starts_at": assignment.starts_at.isoformat(),
            "expires_at": (
                assignment.expires_at.isoformat()
                if assignment.expires_at is not None
                else None
            ),
        }
    }


@router.delete(
    "/organizations/{organization_id}/auditor-assignments/{assignment_id}",
    dependencies=[Depends(get_current_session)],
)
async def revoke_organization_auditor_assignment(
    organization_id: UUID,
    assignment_id: UUID,
    organization: Organization = Depends(
        require_permission("roles:assign", "audit:read")
    ),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    assignment = await service.revoke_auditor_assignment(
        db, organization.id, account.id, assignment_id
    )
    await db.commit()
    return {
        "data": {
            "id": str(assignment.id),
            "user_id": str(assignment.user_id),
            "status": assignment.status,
            "revoked_at": (
                assignment.revoked_at.isoformat()
                if assignment.revoked_at is not None
                else None
            ),
        }
    }
