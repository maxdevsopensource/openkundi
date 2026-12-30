from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.health import router as health_router
from app.core.config import settings
from app.core.exceptions import OpenKundiException
from app.core.logging import configure_logging
from app.core.middleware import CorrelationIdMiddleware, SecurityHeadersMiddleware
from app.core.redis import create_redis_client
from app.db.session import engine
from app.modules.audit.routes import router as audit_router
from app.modules.auth.routes import router as auth_router
from app.modules.authorization.routes import router as authorization_router
from app.modules.finance.routes import router as finance_router
from app.modules.governance.routes import router as governance_router
from app.modules.notifications.routes import router as notifications_router
from app.modules.organizations.routes import router as organizations_router
from app.shared.exception_handlers import (
    openkundi_exception_handler,
    request_validation_handler,
    starlette_http_exception_handler,
    unexpected_exception_handler,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client = create_redis_client()
    app.state.redis = redis_client

    try:
        yield
    finally:
        await redis_client.aclose()
        await engine.dispose()


def create_app() -> FastAPI:
    configure_logging(settings.log_level)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="OpenKundi REST API foundation.",
        debug=settings.debug,
        docs_url="/docs" if settings.app_environment != "production" else None,
        redoc_url="/redoc" if settings.app_environment == "development" else None,
        openapi_url="/openapi.json" if settings.app_environment != "production" else None,
        lifespan=lifespan,
        servers=[{"url": settings.api_v1_prefix}],
    )

    application.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-CSRF-Token"],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(CorrelationIdMiddleware)

    application.add_exception_handler(OpenKundiException, openkundi_exception_handler)
    application.add_exception_handler(RequestValidationError, request_validation_handler)
    application.add_exception_handler(StarletteHTTPException, starlette_http_exception_handler)
    application.add_exception_handler(Exception, unexpected_exception_handler)

    application.include_router(health_router, prefix=settings.api_v1_prefix)
    application.include_router(auth_router, prefix=settings.api_v1_prefix)
    application.include_router(authorization_router, prefix=settings.api_v1_prefix)
    application.include_router(audit_router, prefix=settings.api_v1_prefix)
    application.include_router(organizations_router, prefix=settings.api_v1_prefix)
    application.include_router(governance_router, prefix=settings.api_v1_prefix)
    application.include_router(finance_router, prefix=settings.api_v1_prefix)
    application.include_router(notifications_router, prefix=settings.api_v1_prefix)

    @application.get("/", tags=["Root"])
    async def root(request: Request) -> dict[str, str]:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "status": "running",
            "request_id": getattr(request.state, "request_id", ""),
        }

    return application


app = create_app()
