from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Path
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_account
from app.core.exceptions import (
    AuthenticationRequiredException,
    AuthorizationDeniedException,
)
from app.core.organization_dependencies import get_organization_context
from app.db.session import get_db, set_actor_context, set_organization_context
from app.models.audit import AuditorAssignment
from app.models.authorization import (
    OrganizationMembershipRole,
    OrganizationRole,
    OrganizationRolePermission,
    Permission,
)
from app.models.identity import User
from app.models.organizations import Organization, OrganizationMembership
from app.modules.authorization.catalog import PERMISSIONS_BY_KEY


async def _active_membership(
    db: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> OrganizationMembership | None:
    return await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.status == "active",
        )
    )


async def _active_auditor_assignment(
    db: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> AuditorAssignment | None:
    now = datetime.now(UTC)
    return await db.scalar(
        select(AuditorAssignment).where(
            AuditorAssignment.organization_id == organization_id,
            AuditorAssignment.user_id == user_id,
            AuditorAssignment.assignment_type.in_(["temporary", "permanent"]),
            AuditorAssignment.status == "active",
            AuditorAssignment.revoked_at.is_(None),
            AuditorAssignment.starts_at <= now,
            or_(
                AuditorAssignment.expires_at.is_(None),
                AuditorAssignment.expires_at > now,
            ),
        ).limit(1)
    )


async def get_effective_permissions(
    db: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    *,
    allow_auditor: bool = False,
) -> set[str]:
    membership = await _active_membership(db, organization_id, user_id)
    if membership is None and not allow_auditor:
        raise AuthenticationRequiredException()

    permission_keys: set[str] = set()
    if membership is not None:
        rows = await db.scalars(
            select(Permission.key)
            .join(
                OrganizationRolePermission,
                and_(
                    OrganizationRolePermission.organization_id
                    == Permission.organization_id,
                    OrganizationRolePermission.permission_id == Permission.id,
                ),
            )
            .join(
                OrganizationRole,
                and_(
                    OrganizationRole.organization_id
                    == OrganizationRolePermission.organization_id,
                    OrganizationRole.id == OrganizationRolePermission.role_id,
                ),
            )
            .join(
                OrganizationMembershipRole,
                and_(
                    OrganizationMembershipRole.organization_id
                    == OrganizationRole.organization_id,
                    OrganizationMembershipRole.role_id == OrganizationRole.id,
                ),
            )
            .where(
                OrganizationRolePermission.organization_id == organization_id,
                OrganizationRole.organization_id == organization_id,
                OrganizationRole.status == "active",
                Permission.status == "active",
                Permission.key.in_(PERMISSIONS_BY_KEY),
                OrganizationMembershipRole.organization_id == organization_id,
                OrganizationMembershipRole.membership_id == membership.id,
                OrganizationMembershipRole.status == "active",
            )
        )
        permission_keys.update(rows.all())

    if allow_auditor and await _active_auditor_assignment(
        db, organization_id, user_id
    ):
        audit_permission = await db.scalar(
            select(Permission.id).where(
                Permission.organization_id == organization_id,
                Permission.key == "audit:read",
                Permission.status == "active",
            )
        )
        if audit_permission is not None:
            permission_keys.add("audit:read")

    if membership is None and not permission_keys:
        raise AuthenticationRequiredException()
    return permission_keys


async def get_organization_or_auditor_context(
    organization_id: Annotated[UUID, Path()],
    account: Annotated[User, Depends(get_current_account)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Organization:
    await set_actor_context(db, account.id)
    await set_organization_context(db, organization_id)
    membership = await _active_membership(db, organization_id, account.id)
    auditor_assignment = None
    if membership is None:
        auditor_assignment = await _active_auditor_assignment(
            db, organization_id, account.id
        )
    if membership is None and auditor_assignment is None:
        raise AuthenticationRequiredException()

    organization = await db.scalar(
        select(Organization).where(
            Organization.id == organization_id,
            Organization.status.not_in(["suspended", "archived"]),
        )
    )
    if organization is None:
        raise AuthenticationRequiredException()
    return organization


def require_permission(
    *permission_keys: str,
    require_all: bool = True,
    allow_auditor: bool = False,
) -> Callable[..., Awaitable[Organization]]:
    if not permission_keys:
        raise ValueError("At least one permission key is required.")
    if allow_auditor and set(permission_keys) != {"audit:read"}:
        raise ValueError("Auditor context is limited to the audit:read permission.")

    if allow_auditor:

        async def auditor_dependency(
            organization_id: Annotated[UUID, Path()],
            account: Annotated[User, Depends(get_current_account)],
            organization: Annotated[
                Organization, Depends(get_organization_or_auditor_context)
            ],
            db: Annotated[AsyncSession, Depends(get_db)],
        ) -> Organization:
            effective = await get_effective_permissions(
                db, organization_id, account.id, allow_auditor=True
            )
            _check_permissions(permission_keys, effective, require_all)
            return organization

        return auditor_dependency

    async def member_dependency(
        organization_id: Annotated[UUID, Path()],
        account: Annotated[User, Depends(get_current_account)],
        organization: Annotated[
            Organization, Depends(get_organization_context)
        ],
        db: Annotated[AsyncSession, Depends(get_db)],
    ) -> Organization:
        effective = await get_effective_permissions(
            db, organization_id, account.id
        )
        _check_permissions(permission_keys, effective, require_all)
        return organization

    return member_dependency


def _check_permissions(
    requested: tuple[str, ...],
    effective: set[str],
    require_all: bool,
) -> None:
    authorized = all(key in effective for key in requested) if require_all else any(
        key in effective for key in requested
    )
    if not authorized:
        raise AuthorizationDeniedException()
