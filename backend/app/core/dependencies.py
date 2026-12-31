from datetime import UTC, datetime
from typing import Annotated, Protocol

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthenticationRequiredException
from app.db.session import get_db, set_actor_context, set_organization_context
from app.models.identity import User, UserSession
from app.models.organizations import OrganizationMembership
from app.modules.auth.csrf import validate_csrf
from app.modules.auth.development_fixture import (
    development_bootstrap_enabled,
    is_development_fixture_user,
)
from app.modules.auth.security import hash_sha256


class AuthenticatedPrincipal(Protocol):
    @property
    def account_id(self) -> str: ...

    @property
    def account_status(self) -> str: ...


async def get_authenticated_account() -> AuthenticatedPrincipal:
    """Dependency interface for the future authentication implementation."""
    raise AuthenticationRequiredException()


async def get_optional_account(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User | None:
    raw = request.cookies.get(settings.session_cookie_name)
    if not raw:
        authorization = request.headers.get("Authorization", "")
        if not authorization.lower().startswith("bearer "):
            return None
        try:
            bearer_user = await get_bearer_account(db, authorization[7:].strip())
            from app.modules.auth.tokens import verify_access_token
            payload = verify_access_token(authorization[7:].strip())
            session = await db.scalar(
                select(UserSession).where(
                    UserSession.id == payload["sid"],
                    UserSession.revoked_at.is_(None),
                    UserSession.session_type == "external",
                )
            )
            if session is not None:
                request.state.session = session
                request.state.user = bearer_user
            return bearer_user
        except AuthenticationRequiredException:
            return None

    session_hash = hash_sha256(raw)
    session = await db.scalar(
        select(UserSession).where(
            UserSession.session_hash == session_hash,
            UserSession.revoked_at.is_(None),
        )
    )
    if session is None:
        return None
    now = datetime.now(UTC)
    expires_at = session.idle_expires_at or session.expires_at
    absolute_expires_at = session.absolute_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if absolute_expires_at is not None and absolute_expires_at.tzinfo is None:
        absolute_expires_at = absolute_expires_at.replace(tzinfo=UTC)
    if expires_at <= now or (absolute_expires_at is not None and absolute_expires_at <= now):
        return None
    user = await db.scalar(select(User).where(User.id == session.user_id))
    if (
        user is None
        or not user.is_active
        or user.status == "disabled"
        or (
            is_development_fixture_user(user.id)
            and not development_bootstrap_enabled()
        )
    ):
        return None
    request.state.session = session
    request.state.user = user
    await set_actor_context(db, user.id)
    if session.organization_id is not None:
        membership = await db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == session.organization_id,
                OrganizationMembership.user_id == user.id,
                OrganizationMembership.status == "active",
            )
        )
        if membership is not None:
            await set_organization_context(db, session.organization_id)
        else:
            session.organization_id = None
            await db.commit()
    return user


async def get_bearer_account(db: AsyncSession, token: str) -> User:
    from app.modules.auth.tokens import verify_access_token

    payload = verify_access_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationRequiredException()
    user = await db.scalar(select(User).where(User.id == user_id))
    if (
        user is None
        or not user.is_active
        or user.status == "disabled"
        or (
            is_development_fixture_user(user.id)
            and not development_bootstrap_enabled()
        )
    ):
        raise AuthenticationRequiredException()
    return user


async def get_current_account(
    account: Annotated[User | None, Depends(get_optional_account)],
) -> User:
    if account is None:
        raise AuthenticationRequiredException()
    return account


async def get_current_session(
    request: Request,
    account: Annotated[User, Depends(get_current_account)],
) -> UserSession:
    session = getattr(request.state, "session", None)
    if session is None:
        raise AuthenticationRequiredException()
    if request.method.upper() not in {"GET", "HEAD", "OPTIONS"} and not await validate_csrf(request, session):
        raise AuthenticationRequiredException()
    return session
