from datetime import UTC, datetime, timedelta
from secrets import token_hex
from typing import Any

import jwt

from app.core.config import settings
from app.core.exceptions import AuthenticationRequiredException

runtime_jwt_secret = token_hex(32)


def jwt_secret() -> str:
    if settings.secret_key is not None:
        return settings.secret_key.get_secret_value()
    return runtime_jwt_secret


def create_access_token(user_id: str, session_id: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "sid": session_id,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.external_access_minutes),
    }
    return jwt.encode(payload, jwt_secret(), algorithm="HS256")


def create_refresh_token(user_id: str, session_id: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "sid": session_id,
        "type": "refresh",
        "jti": token_hex(32),
        "iat": now,
        "exp": now + timedelta(days=settings.external_refresh_days),
    }
    return jwt.encode(payload, jwt_secret(), algorithm="HS256")


def verify_access_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, jwt_secret(), algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AuthenticationRequiredException() from exc
    if payload.get("type") != "access":
        raise AuthenticationRequiredException()
    return payload


def verify_refresh_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, jwt_secret(), algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AuthenticationRequiredException() from exc
    if payload.get("type") != "refresh":
        raise AuthenticationRequiredException()
    return payload
