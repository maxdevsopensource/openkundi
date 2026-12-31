from ipaddress import ip_address

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConflictException, ResourceNotFoundException
from app.db.session import set_actor_context, set_organization_context
from app.models.authorization import OrganizationMembershipRole, OrganizationRole
from app.models.identity import User
from app.models.organizations import Organization, OrganizationMembership
from app.modules.auth.audit import record_auth_event
from app.modules.auth.development_fixture import (
    DEVELOPMENT_ACCOUNT_EMAIL,
    DEVELOPMENT_ACCOUNT_ID,
    DEVELOPMENT_ACCOUNT_NAME,
    DEVELOPMENT_ORGANIZATION_ID,
    DEVELOPMENT_ORGANIZATION_NAME,
    development_bootstrap_enabled,
)
from app.modules.auth.security import hash_password, verify_password
from app.modules.organizations.service import create_organization
from app.schemas.organizations import OrganizationCreateRequest

DEVELOPMENT_ORGANIZATION = OrganizationCreateRequest(
    name=DEVELOPMENT_ORGANIZATION_NAME,
    country_code="KE",
    currency_code="KES",
    timezone="Africa/Nairobi",
)


def require_development_bootstrap_request(request: Request) -> None:
    if not development_bootstrap_enabled():
        raise ResourceNotFoundException()

    client_host = request.client.host if request.client else None
    try:
        is_loopback = client_host is not None and ip_address(client_host).is_loopback
    except ValueError:
        is_loopback = False

    if (
        not is_loopback
        or request.headers.get("origin") not in settings.cors_allowed_origins
    ):
        raise ResourceNotFoundException()


async def ensure_development_workspace(
    db: AsyncSession,
    request_id: str,
) -> tuple[User, Organization]:
    configured_password = settings.dev_dashboard_bootstrap_password
    if configured_password is None or not configured_password.get_secret_value():
        raise RuntimeError(
            "Development dashboard bootstrap password is missing despite enabled configuration."
        )
    password = configured_password.get_secret_value()

    user = await db.scalar(
        select(User).where(User.normalized_email == DEVELOPMENT_ACCOUNT_EMAIL)
    )
    if user is None:
        conflicting_user = await db.get(User, DEVELOPMENT_ACCOUNT_ID)
        if conflicting_user is not None:
            raise ConflictException(
                "The deterministic development account identifier is already in use."
            )
        user = User(
            id=DEVELOPMENT_ACCOUNT_ID,
            email=DEVELOPMENT_ACCOUNT_EMAIL,
            normalized_email=DEVELOPMENT_ACCOUNT_EMAIL,
            full_name=DEVELOPMENT_ACCOUNT_NAME,
            status="active",
            is_active=True,
            password_hash=hash_password(password),
        )
        db.add(user)
        await db.flush()
        await record_auth_event(
            db,
            request_id=request_id,
            action="account.development_fixture_bootstrap",
            outcome="success",
            actor_user_id=str(user.id),
            metadata={"fixture": "developer"},
        )
    elif (
        user.id != DEVELOPMENT_ACCOUNT_ID
        or user.email != DEVELOPMENT_ACCOUNT_EMAIL
        or user.full_name != DEVELOPMENT_ACCOUNT_NAME
        or not user.is_active
        or user.status != "active"
        or user.password_hash is None
        or not verify_password(user.password_hash, password)
    ):
        raise ConflictException(
            "The development account already exists with different data or credentials; "
            "no existing user data was changed."
        )

    await set_actor_context(db, user.id)
    organization = await db.get(Organization, DEVELOPMENT_ORGANIZATION_ID)
    if organization is None:
        organization, _ = await create_organization(
            db,
            user,
            request_id,
            DEVELOPMENT_ORGANIZATION,
            organization_id=DEVELOPMENT_ORGANIZATION_ID,
        )
    else:
        await set_organization_context(db, organization.id)
        if (
            organization.name != DEVELOPMENT_ORGANIZATION_NAME
            or organization.country_code != DEVELOPMENT_ORGANIZATION.country_code
            or organization.currency_code != DEVELOPMENT_ORGANIZATION.currency_code
            or organization.timezone != DEVELOPMENT_ORGANIZATION.timezone
            or organization.status != "active"
        ):
            raise ConflictException(
                "The development workspace already exists with different data; "
                "no existing organization data was changed."
            )

        membership = await db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization.id,
                OrganizationMembership.user_id == user.id,
                OrganizationMembership.status == "active",
            )
        )
        if membership is None:
            raise ConflictException(
                "The development workspace membership is missing or inactive; "
                "no existing organization data was changed."
            )

        administrator_assignment = await db.scalar(
            select(OrganizationMembershipRole.id)
            .join(OrganizationRole, OrganizationRole.id == OrganizationMembershipRole.role_id)
            .where(
                OrganizationMembershipRole.organization_id == organization.id,
                OrganizationMembershipRole.membership_id == membership.id,
                OrganizationMembershipRole.status == "active",
                OrganizationRole.organization_id == organization.id,
                OrganizationRole.name == "Organization Administrator",
                OrganizationRole.role_type == "system",
                OrganizationRole.status == "active",
            )
        )
        if administrator_assignment is None:
            raise ConflictException(
                "The development workspace administrator assignment is missing or inactive; "
                "no existing organization data was changed."
            )

    return user, organization
