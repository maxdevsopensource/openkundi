from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException
from app.db.session import set_actor_context, set_organization_context
from app.models.audit import AuditEvent
from app.models.authorization import OrganizationMembershipRole
from app.models.identity import User
from app.models.organizations import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipHistory,
)
from app.modules.authorization.service import initialize_organization_authorization
from app.schemas.organizations import OrganizationCreateRequest


async def record_organization_audit(
    db: AsyncSession,
    organization_id: UUID | None,
    actor_user_id: UUID,
    request_id: str,
    action: str,
    outcome: str,
    metadata: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action=action,
            resource_type="organization",
            resource_id=organization_id,
            outcome=outcome,
            request_id=request_id,
            metadata=metadata,
        )
    )


async def create_organization(
    db: AsyncSession,
    account: User,
    request_id: str,
    payload: OrganizationCreateRequest,
    organization_id: UUID | None = None,
) -> tuple[Organization, OrganizationMembership]:
    normalized_name = payload.name.strip()
    existing = await db.scalar(
        select(Organization).where(
            Organization.country_code == payload.country_code,
            Organization.currency_code == payload.currency_code,
            Organization.name.ilike(normalized_name),
        )
    )
    if existing is not None:
        raise ConflictException("An organization with this name already exists in the same country.")

    await set_actor_context(db, account.id)

    organization = Organization(
        name=normalized_name,
        country_code=payload.country_code,
        currency_code=payload.currency_code,
        timezone=payload.timezone,
        status="active",
    )
    if organization_id is not None:
        organization.id = organization_id
    db.add(organization)
    await db.flush()

    await set_organization_context(db, organization.id)

    membership = OrganizationMembership(
        organization_id=organization.id,
        user_id=account.id,
        status="active",
        joined_at=datetime.now(UTC),
    )
    db.add(membership)
    await db.flush()

    role = await initialize_organization_authorization(db, organization.id)

    db.add(
        OrganizationMembershipRole(
            organization_id=organization.id,
            membership_id=membership.id,
            role_id=role.id,
            status="active",
        )
    )
    db.add(
        OrganizationMembershipHistory(
            organization_id=organization.id,
            membership_id=membership.id,
            previous_status=None,
            new_status="active",
            changed_by=account.id,
        )
    )
    await record_organization_audit(
        db,
        organization.id,
        account.id,
        request_id,
        "organization.register",
        "success",
        {"initial_administrator": True},
    )
    await db.commit()
    await db.refresh(organization)
    return organization, membership
