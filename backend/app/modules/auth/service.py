from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AuthenticationRequiredException,
    ConflictException,
)
from app.models.identity import (
    PasswordRecoveryToken,
    User,
    UserSession,
)
from app.modules.auth.audit import record_auth_event
from app.modules.auth.development_fixture import (
    development_bootstrap_enabled,
    is_development_fixture_user,
)
from app.modules.auth.security import (
    generate_secret,
    hash_password,
    hash_sha256,
    password_needs_rehash,
    verify_password,
)


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def validate_password_policy(password: str) -> None:
    if len(password) < settings.password_min_length:
        raise AuthenticationRequiredException()


async def register_account(
    db: AsyncSession,
    request_id: str,
    email: str,
    password: str,
    full_name: str,
) -> User:
    validate_password_policy(password)
    normalized_email = normalize_email(email)
    existing = await db.scalar(
        select(User).where(User.normalized_email == normalized_email)
    )
    if existing is not None:
        raise ConflictException("An account with this email already exists.")

    user = User(
        email=email.strip(),
        normalized_email=normalized_email,
        full_name=full_name.strip(),
        status="pending_verification",
        is_active=True,
        password_hash=hash_password(password),
    )
    db.add(user)
    await db.flush()
    await record_auth_event(
        db,
        request_id=request_id,
        action="account.register",
        outcome="success",
        actor_user_id=str(user.id),
        metadata={"status": "pending_verification"},
    )
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_account(
    db: AsyncSession,
    request_id: str,
    email: str,
    password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[User, UserSession, str, str]:
    normalized_email = normalize_email(email)
    user = await db.scalar(
        select(User).where(User.normalized_email == normalized_email)
    )
    if user is None or not verify_password(user.password_hash or "", password):
        await record_auth_event(
            db,
            request_id=request_id,
            action="auth.login",
            outcome="failure",
            metadata={"reason": "invalid_credentials"},
        )
        await db.commit()
        raise AuthenticationRequiredException()
    if (
        not user.is_active
        or user.status != "active"
        or (
            is_development_fixture_user(user.id)
            and not development_bootstrap_enabled()
        )
    ):
        await record_auth_event(
            db,
            request_id=request_id,
            action="auth.login",
            outcome="failure",
            actor_user_id=str(user.id),
            metadata={"reason": "account_not_active"},
        )
        await db.commit()
        raise AuthenticationRequiredException()

    if password_needs_rehash(user.password_hash or ""):
        user.password_hash = hash_password(password)

    now = datetime.now(UTC)
    raw_session = generate_secret(48)
    csrf_token = generate_secret(32)
    session = UserSession(
        user_id=user.id,
        session_hash=hash_sha256(raw_session),
        expires_at=now + timedelta(hours=settings.session_absolute_hours),
        idle_expires_at=now + timedelta(minutes=settings.session_idle_minutes),
        absolute_expires_at=now + timedelta(hours=settings.session_absolute_hours),
        last_seen_at=now,
        ip_address=ip_address,
        user_agent=user_agent,
        session_type="browser",
        csrf_token_hash=hash_sha256(csrf_token),
    )
    db.add(session)
    await db.flush()
    await record_auth_event(
        db,
        request_id=request_id,
        action="auth.login",
        outcome="success",
        actor_user_id=str(user.id),
        metadata={"session_type": "browser"},
    )
    await db.commit()
    await db.refresh(session)
    return user, session, raw_session, csrf_token


async def revoke_session(
    db: AsyncSession,
    request_id: str,
    session: UserSession,
) -> None:
    if session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
    await record_auth_event(
        db,
        request_id=request_id,
        action="auth.logout",
        outcome="success",
        actor_user_id=str(session.user_id),
        metadata={"session_id": str(session.id)},
    )
    await db.commit()


async def revoke_all_sessions(
    db: AsyncSession,
    request_id: str,
    user_id: UUID,
) -> None:
    sessions = (
        await db.scalars(
            select(UserSession).where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
        )
    ).all()
    now = datetime.now(UTC)
    for session in sessions:
        session.revoked_at = now
    await record_auth_event(
        db,
        request_id=request_id,
        action="auth.sessions.revoke_all",
        outcome="success",
        actor_user_id=str(user_id),
    )
    await db.commit()


async def create_recovery_token(
    db: AsyncSession,
    request_id: str,
    email: str,
) -> str | None:
    normalized_email = normalize_email(email)
    user = await db.scalar(
        select(User).where(User.normalized_email == normalized_email)
    )
    if user is None or not user.is_active:
        await record_auth_event(
            db,
            request_id=request_id,
            action="auth.password_recovery",
            outcome="success",
            metadata={"email_match": "hidden"},
        )
        await db.commit()
        return None

    raw_token = generate_secret(48)
    recovery = PasswordRecoveryToken(
        user_id=user.id,
        token_hash=hash_sha256(raw_token),
        expires_at=datetime.now(UTC) + timedelta(minutes=settings.password_recovery_minutes),
    )
    db.add(recovery)
    await record_auth_event(
        db,
        request_id=request_id,
        action="auth.password_recovery",
        outcome="success",
        actor_user_id=str(user.id),
    )
    await db.commit()
    return raw_token


async def reset_password(
    db: AsyncSession,
    request_id: str,
    raw_token: str,
    password: str,
) -> None:
    validate_password_policy(password)
    token_hash = hash_sha256(raw_token)
    recovery = await db.scalar(
        select(PasswordRecoveryToken).where(
            PasswordRecoveryToken.token_hash == token_hash,
            PasswordRecoveryToken.consumed_at.is_(None),
        )
    )
    now = datetime.now(UTC)
    if recovery is None:
        raise ConflictException("The password reset token is invalid or has already been used.")
    expires_at = recovery.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        raise ConflictException("The password reset token has expired.")

    user = await db.scalar(select(User).where(User.id == recovery.user_id))
    if user is None:
        raise ConflictException("The password reset token is invalid.")
    recovery.consumed_at = now
    user.password_hash = hash_password(password)
    await revoke_all_sessions(db, request_id, user.id)
    await record_auth_event(
        db,
        request_id=request_id,
        action="auth.password_reset",
        outcome="success",
        actor_user_id=str(user.id),
    )
    await db.commit()
