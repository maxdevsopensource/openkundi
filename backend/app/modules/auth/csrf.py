from fastapi import Request

from app.core.config import settings
from app.models.identity import UserSession
from app.modules.auth.security import hash_sha256

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


async def validate_csrf(request: Request, session: UserSession) -> bool:
    if request.method.upper() in SAFE_METHODS:
        return True

    authorization = request.headers.get("Authorization")
    if authorization and authorization.lower().startswith("bearer "):
        return True

    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get(settings.csrf_header_name)
    if not cookie_token or not header_token:
        return False
    if cookie_token != header_token:
        return False
    if not session.csrf_token_hash:
        return False
    return session.csrf_token_hash == hash_sha256(cookie_token)
