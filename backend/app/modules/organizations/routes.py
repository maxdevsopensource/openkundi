from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import require_permission
from app.core.dependencies import get_current_account, get_current_session
from app.core.exceptions import AuthenticationRequiredException, ConflictException
from app.core.organization_dependencies import get_organization_context
from app.db.session import get_db, set_actor_context, set_organization_context
from app.models.audit import AuditEvent
from app.models.authorization import OrganizationMembershipRole
from app.models.identity import User, UserSession
from app.models.organizations import (
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
    OrganizationMembershipHistory,
)
from app.modules.authorization.service import initialize_organization_authorization
from app.schemas.organizations import (
    InvitationCreateRequest,
    MembershipUpdateRequest,
    OrganizationCreateRequest,
)

router = APIRouter(tags=["Organizations"])


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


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


@router.post(
    "/organizations",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def register_organization(
    payload: OrganizationCreateRequest,
    request: Request,
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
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
        get_request_id(request),
        "organization.register",
        "success",
        {"initial_administrator": True},
    )
    await db.commit()
    await db.refresh(organization)

    return {
        "data": {
            "organization": {
                "id": str(organization.id),
                "name": organization.name,
                "country_code": organization.country_code,
                "currency_code": organization.currency_code,
                "timezone": organization.timezone,
                "status": organization.status,
            },
            "membership": {
                "id": str(membership.id),
                "organization_id": str(membership.organization_id),
                "status": membership.status,
            },
        }
    }


@router.get("/me/organizations")
async def list_my_organizations(
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    memberships = (
        await db.scalars(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == account.id,
                OrganizationMembership.status == "active",
            )
        )
    ).all()
    if not memberships:
        return {"data": [], "pagination": {"page": 1, "page_size": 25, "total": 0, "total_pages": 0}}

    organization_ids = [membership.organization_id for membership in memberships]
    organizations = (
        await db.scalars(
            select(Organization).where(
                Organization.id.in_(organization_ids),
                Organization.status != "suspended",
                Organization.status != "archived",
            )
        )
    ).all()
    return {
        "data": [
            {
                "id": str(organization.id),
                "name": organization.name,
                "country_code": organization.country_code,
                "currency_code": organization.currency_code,
                "timezone": organization.timezone,
                "status": organization.status,
            }
            for organization in organizations
        ],
        "pagination": {
            "page": 1,
            "page_size": 25,
            "total": len(organizations),
            "total_pages": 1 if organizations else 0,
        },
    }


@router.post("/me/organizations/{organization_id}/select")
async def select_workspace(
    organization_id: UUID,
    request: Request,
    account: User = Depends(get_current_account),
    session: UserSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await set_actor_context(db, account.id)
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == account.id,
            OrganizationMembership.status == "active",
        )
    )
    if membership is None:
        raise AuthenticationRequiredException()

    organization = await db.scalar(
        select(Organization).where(
            Organization.id == organization_id,
            Organization.status.not_in(["suspended", "archived"]),
        )
    )
    if organization is None:
        raise AuthenticationRequiredException()

    await set_organization_context(db, organization.id)
    session.organization_id = organization.id
    await record_organization_audit(
        db,
        organization.id,
        account.id,
        get_request_id(request),
        "workspace.select",
        "success",
    )
    await db.commit()
    return {
        "data": {
            "organization": {
                "id": str(organization.id),
                "name": organization.name,
                "status": organization.status,
            }
        }
    }


@router.get("/organizations/{organization_id}")
async def get_organization(
    organization_id: UUID,
    organization: Organization = Depends(get_organization_context),
) -> dict:
    del organization_id
    return {
        "data": {
            "id": str(organization.id),
            "name": organization.name,
            "country_code": organization.country_code,
            "currency_code": organization.currency_code,
            "timezone": organization.timezone,
            "status": organization.status,
        }
    }


@router.get("/organizations/{organization_id}/memberships")
async def list_memberships(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("memberships:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    memberships = (
        await db.scalars(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization.id,
                OrganizationMembership.status != "revoked",
            )
        )
    ).all()
    return {
        "data": [
            {
                "id": str(membership.id),
                "organization_id": str(membership.organization_id),
                "user_id": str(membership.user_id),
                "status": membership.status,
                "joined_at": membership.joined_at.isoformat() if membership.joined_at else None,
            }
            for membership in memberships
        ]
    }


@router.post(
    "/organizations/{organization_id}/memberships/invitations",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_invitation(
    organization_id: UUID,
    payload: InvitationCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("memberships:invite")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    invitation = OrganizationInvitation(
        organization_id=organization.id,
        email=payload.email.strip().casefold(),
        invited_by=account.id,
        status="pending",
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    db.add(invitation)
    await db.flush()
    await record_organization_audit(
        db,
        organization.id,
        account.id,
        get_request_id(request),
        "organization.membership.invitation",
        "success",
        {"invitation_id": str(invitation.id)},
    )
    await db.commit()
    return {
        "data": {
            "id": str(invitation.id),
            "organization_id": str(invitation.organization_id),
            "status": invitation.status,
            "expires_at": invitation.expires_at.isoformat(),
        }
    }


@router.post(
    "/organizations/{organization_id}/memberships/invitations/{invitation_id}/accept",
    dependencies=[Depends(get_current_session)],
)
async def accept_invitation(
    organization_id: UUID,
    invitation_id: UUID,
    request: Request,
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await set_actor_context(db, account.id)
    await set_organization_context(db, organization_id)
    invitation = await db.scalar(
        select(OrganizationInvitation).where(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == organization_id,
        )
    )
    if (
        invitation is None
        or invitation.status != "pending"
        or invitation.email != account.normalized_email
        or invitation.expires_at <= datetime.now(UTC)
    ):
        raise AuthenticationRequiredException()

    existing = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == account.id,
        )
    )
    if existing is not None:
        raise ConflictException("The account already has a membership in this organization.")

    membership = OrganizationMembership(
        organization_id=organization_id,
        user_id=account.id,
        status="active",
        joined_at=datetime.now(UTC),
    )
    invitation.status = "accepted"
    invitation.accepted_at = datetime.now(UTC)
    db.add(membership)
    await db.flush()
    db.add(
        OrganizationMembershipHistory(
            organization_id=organization_id,
            membership_id=membership.id,
            previous_status=None,
            new_status="active",
            changed_by=account.id,
        )
    )
    await record_organization_audit(
        db,
        organization_id,
        account.id,
        get_request_id(request),
        "organization.membership.accept",
        "success",
    )
    await db.commit()
    return {"data": {"id": str(membership.id), "status": membership.status}}


@router.post(
    "/organizations/{organization_id}/memberships/invitations/{invitation_id}/revoke",
    dependencies=[Depends(get_current_session)],
)
async def revoke_invitation(
    organization_id: UUID,
    invitation_id: UUID,
    request: Request,
    organization: Organization = Depends(require_permission("memberships:invite")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    invitation = await db.scalar(
        select(OrganizationInvitation).where(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == organization.id,
        )
    )
    if invitation is None:
        raise AuthenticationRequiredException()
    invitation.status = "revoked"
    await record_organization_audit(
        db,
        organization.id,
        account.id,
        get_request_id(request),
        "organization.membership.invitation.revoke",
        "success",
    )
    await db.commit()
    return {"data": {"id": str(invitation.id), "status": invitation.status}}


@router.patch(
    "/organizations/{organization_id}/memberships/{membership_id}",
    dependencies=[Depends(get_current_session)],
)
async def update_membership_status(
    organization_id: UUID,
    membership_id: UUID,
    payload: MembershipUpdateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("memberships:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.id == membership_id,
            OrganizationMembership.organization_id == organization.id,
        )
    )
    if membership is None:
        raise AuthenticationRequiredException()
    if membership.user_id == account.id:
        raise AuthenticationRequiredException()
    previous_status = membership.status
    membership.status = payload.status
    if payload.status == "revoked":
        membership.revoked_at = datetime.now(UTC)
    db.add(
        OrganizationMembershipHistory(
            organization_id=organization.id,
            membership_id=membership.id,
            previous_status=previous_status,
            new_status=membership.status,
            changed_by=account.id,
        )
    )
    await record_organization_audit(
        db,
        organization.id,
        account.id,
        get_request_id(request),
        "organization.membership.status",
        "success",
        {"membership_id": str(membership.id), "status": membership.status},
    )
    await db.commit()
    return {"data": {"id": str(membership.id), "status": membership.status}}


@router.delete(
    "/organizations/{organization_id}/memberships/{membership_id}",
    dependencies=[Depends(get_current_session)],
)
async def revoke_membership(
    organization_id: UUID,
    membership_id: UUID,
    request: Request,
    organization: Organization = Depends(require_permission("memberships:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.id == membership_id,
            OrganizationMembership.organization_id == organization.id,
        )
    )
    if membership is None:
        raise AuthenticationRequiredException()
    if membership.user_id == account.id:
        raise AuthenticationRequiredException()
    previous_status = membership.status
    membership.status = "revoked"
    membership.revoked_at = datetime.now(UTC)
    db.add(
        OrganizationMembershipHistory(
            organization_id=organization.id,
            membership_id=membership.id,
            previous_status=previous_status,
            new_status="revoked",
            changed_by=account.id,
        )
    )
    await record_organization_audit(
        db,
        organization.id,
        account.id,
        get_request_id(request),
        "organization.membership.revoke",
        "success",
    )
    await db.commit()
    return {"data": {"id": str(membership.id), "status": membership.status}}
