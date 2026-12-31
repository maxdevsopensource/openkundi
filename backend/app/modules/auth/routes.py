from datetime import UTC, datetime
from typing import Literal, cast

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_account, get_current_session
from app.core.exceptions import AuthenticationRequiredException
from app.db.session import get_db
from app.models.identity import User, UserSession
from app.modules.auth.audit import record_auth_event
from app.modules.auth.development_fixture import (
    DEVELOPMENT_ACCOUNT_EMAIL,
    development_bootstrap_enabled,
    is_development_fixture_user,
)
from app.modules.auth.rate_limit import enforce_auth_rate_limit
from app.modules.auth.security import (
    generate_secret,
    hash_password,
    hash_sha256,
    verify_password,
)
from app.modules.auth.service import (
    authenticate_account,
    create_recovery_token,
    normalize_email,
    register_account,
    reset_password,
    revoke_all_sessions,
    revoke_session,
    validate_password_policy,
)
from app.modules.auth.tokens import (
    create_access_token,
    create_refresh_token,
    verify_refresh_token,
)
from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    PasswordRecoveryConfirmRequest,
    PasswordRecoveryRequest,
    RefreshRequest,
    RegisterRequest,
)
from app.services.development_dashboard import (
    ensure_development_workspace,
    require_development_bootstrap_request,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def set_browser_cookies(response: Response, raw_session: str, csrf_token: str, expires_at: datetime) -> None:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    expires_at = expires_at.astimezone(UTC)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_session,
        httponly=settings.session_cookie_httponly,
        secure=settings.session_cookie_secure,
        samesite=cast(Literal["lax", "strict", "none"], settings.session_cookie_samesite),
        path="/",
        expires=expires_at,
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite=cast(Literal["lax", "strict", "none"], settings.session_cookie_samesite),
        path="/",
        expires=expires_at,
    )


@router.post("/register", status_code=201)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    await enforce_auth_rate_limit(
        f"register:{normalize_email(payload.email)}:{request.client.host if request.client else 'unknown'}"
    )
    user = await register_account(
        db,
        request_id(request),
        str(payload.email),
        payload.password,
        payload.full_name,
    )
    return {
        "data": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "status": user.status,
        }
    }


@router.post("/development/bootstrap")
async def development_dashboard_bootstrap(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict:
    require_development_bootstrap_request(request)
    client_host = request.client.host if request.client else "unknown"
    await enforce_auth_rate_limit(f"development-bootstrap:{client_host}")

    user, organization = await ensure_development_workspace(
        db,
        request_id(request),
    )
    configured_password = settings.dev_dashboard_bootstrap_password
    if configured_password is None:
        raise RuntimeError(
            "Development dashboard bootstrap password is missing despite enabled configuration."
        )
    user, session, raw_session, csrf_token = await authenticate_account(
        db,
        request_id(request),
        DEVELOPMENT_ACCOUNT_EMAIL,
        configured_password.get_secret_value(),
        ip_address=client_host,
        user_agent=request.headers.get("User-Agent"),
    )
    expires_at = session.absolute_expires_at or session.expires_at
    set_browser_cookies(response, raw_session, csrf_token, expires_at)
    return {
        "data": {
            "account": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "status": user.status,
            },
            "authenticated": True,
            "expires_at": expires_at.isoformat(),
            "organizations": [
                {
                    "id": str(organization.id),
                    "name": organization.name,
                    "country_code": organization.country_code,
                    "currency_code": organization.currency_code,
                    "timezone": organization.timezone,
                    "status": organization.status,
                }
            ],
        }
    }


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict:
    await enforce_auth_rate_limit(
        f"login:{normalize_email(payload.email)}:{request.client.host if request.client else 'unknown'}"
    )
    user, session, raw_session, csrf_token = await authenticate_account(
        db,
        request_id(request),
        str(payload.email),
        payload.password,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("User-Agent"),
    )
    expires_at = session.absolute_expires_at or session.expires_at
    set_browser_cookies(response, raw_session, csrf_token, expires_at)
    return {
        "data": {
            "account": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "status": user.status,
            },
            "authenticated": True,
            "expires_at": expires_at.isoformat(),
            "organizations": [],
        }
    }


@router.post("/token")
async def external_login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    await enforce_auth_rate_limit(
        f"login-external:{normalize_email(payload.email)}:{request.client.host if request.client else 'unknown'}"
    )
    user = await db.scalar(select(User).where(User.normalized_email == normalize_email(payload.email)))
    if user is None or not verify_password(user.password_hash or "", payload.password):
        await record_auth_event(
            db,
            request_id=request_id(request),
            action="auth.external_login",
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
        raise AuthenticationRequiredException()

    now = datetime.now(UTC)
    session = UserSession(
        user_id=user.id,
        session_hash=hash_sha256(generate_secret(48)),
        expires_at=now,
        session_type="external",
        absolute_expires_at=now,
        idle_expires_at=None,
        last_seen_at=now,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("User-Agent"),
    )
    db.add(session)
    await db.flush()

    refresh_token = create_refresh_token(str(user.id), str(session.id))
    session.refresh_token_hash = hash_sha256(refresh_token)
    session.refresh_expires_at = now
    from datetime import timedelta
    session.refresh_expires_at = now + timedelta(days=settings.external_refresh_days)
    session.expires_at = session.refresh_expires_at
    access_token = create_access_token(str(user.id), str(session.id))
    await record_auth_event(
        db,
        request_id=request_id(request),
        action="auth.external_login",
        outcome="success",
        actor_user_id=str(user.id),
    )
    await db.commit()
    return {
        "data": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.external_access_minutes * 60,
        }
    }


@router.post("/refresh")
async def refresh(
    payload: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    claims = verify_refresh_token(payload.refresh_token)
    session = await db.scalar(
        select(UserSession).where(
            UserSession.id == claims["sid"],
            UserSession.revoked_at.is_(None),
        )
    )
    if session is None or session.refresh_token_hash != hash_sha256(payload.refresh_token):
        if session is not None:
            session.revoked_at = datetime.now(UTC)
            session.reuse_detected_at = datetime.now(UTC)
            await record_auth_event(
                db,
                request_id=request_id(request),
                action="auth.refresh_reuse",
                outcome="failure",
                actor_user_id=str(session.user_id),
            )
            await db.commit()
        raise AuthenticationRequiredException()
    if session.refresh_expires_at is not None:
        expires_at = session.refresh_expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= datetime.now(UTC):
            raise AuthenticationRequiredException()

    new_refresh = create_refresh_token(str(session.user_id), str(session.id))
    session.refresh_token_hash = hash_sha256(new_refresh)
    session.last_seen_at = datetime.now(UTC)
    access_token = create_access_token(str(session.user_id), str(session.id))
    await record_auth_event(
        db,
        request_id=request_id(request),
        action="auth.refresh",
        outcome="success",
        actor_user_id=str(session.user_id),
    )
    await db.commit()
    return {
        "data": {
            "access_token": access_token,
            "refresh_token": new_refresh,
            "token_type": "bearer",
            "expires_in": settings.external_access_minutes * 60,
        }
    }


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    session: UserSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await revoke_session(db, request_id(request), session)
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    response.status_code = 200
    return response


@router.get("/session")
async def current_session(
    account: User = Depends(get_current_account),
    session: UserSession = Depends(get_current_session),
) -> dict:
    expires_at = session.idle_expires_at or session.absolute_expires_at or session.expires_at
    return {
        "data": {
            "account": {
                "id": str(account.id),
                "email": account.email,
                "full_name": account.full_name,
                "status": account.status,
            },
            "authenticated": True,
            "expires_at": expires_at.isoformat(),
            "organizations": [],
        }
    }


@router.post("/password/change")
async def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    response: Response,
    account: User = Depends(get_current_account),
    session: UserSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
) -> Response:
    del session
    if not verify_password(account.password_hash or "", payload.current_password):
        raise AuthenticationRequiredException()
    validate_password_policy(payload.password)
    account.password_hash = hash_password(payload.password)
    await revoke_all_sessions(db, request_id(request), account.id)
    await record_auth_event(
        db,
        request_id=request_id(request),
        action="auth.password_change",
        outcome="success",
        actor_user_id=str(account.id),
    )
    await db.commit()
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    response.status_code = 200
    return response


@router.post("/password-recovery", status_code=202)
async def password_recovery(
    payload: PasswordRecoveryRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    await enforce_auth_rate_limit(
        f"recovery:{normalize_email(payload.email)}:{request.client.host if request.client else 'unknown'}"
    )
    await create_recovery_token(db, request_id(request), str(payload.email))
    return {"data": {"message": "If the account exists, password recovery instructions have been accepted."}}


@router.post("/password-recovery/confirm")
async def password_recovery_confirm(
    payload: PasswordRecoveryConfirmRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    await reset_password(
        db,
        request_id(request),
        payload.reset_token,
        payload.password,
    )
    return {"data": {"message": "Password reset completed."}}


@router.post("/sessions/revoke-all")
async def revoke_all(
    request: Request,
    response: Response,
    account: User = Depends(get_current_account),
    session: UserSession = Depends(get_current_session),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del session
    await revoke_all_sessions(db, request_id(request), account.id)
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
    response.status_code = 200
    return {"data": {"message": "All sessions revoked."}}
