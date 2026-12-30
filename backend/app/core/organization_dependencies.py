from typing import Annotated
from uuid import UUID

from fastapi import Depends, Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_account
from app.core.exceptions import AuthenticationRequiredException
from app.db.session import get_db, set_actor_context, set_organization_context
from app.models.identity import User
from app.models.organizations import Organization, OrganizationMembership


async def get_organization_context(
    organization_id: Annotated[UUID, Path()],
    account: Annotated[User, Depends(get_current_account)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Organization:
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

    await set_organization_context(db, organization_id)
    organization = await db.scalar(
        select(Organization).where(
            Organization.id == organization_id,
            Organization.status.not_in(["suspended", "archived"]),
        )
    )
    if organization is None:
        raise AuthenticationRequiredException()
    return organization


