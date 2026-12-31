import asyncio
import logging
import os
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta
from typing import cast
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.requests import Request

from app.core.config import Settings, settings
from app.core.dependencies import get_db
from app.core.exceptions import ResourceNotFoundException
from app.main import create_app
from app.models.governance import PolicyAcceptance
from app.models.identity import EmailVerificationToken, User, UserSession
from app.models.organizations import Organization
from app.modules.auth.development_fixture import (
    DEVELOPMENT_ACCOUNT_EMAIL,
    DEVELOPMENT_ORGANIZATION_NAME,
)
from app.services.development_dashboard import require_development_bootstrap_request
from tests._postgres_config import TEST_DATABASE_URL, TEST_ENV

_FIXTURE_PASSWORD = "local-development-fixture-password"
_ORIGIN = "http://127.0.0.1:3000"


def _settings_environment(monkeypatch: pytest.MonkeyPatch, environment: str) -> None:
    monkeypatch.setenv("POSTGRES_DB", TEST_ENV["POSTGRES_DB"])
    monkeypatch.setenv("POSTGRES_USER", TEST_ENV["POSTGRES_USER"])
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-only-password")
    monkeypatch.setenv("REDIS_PASSWORD", "test-only-password")
    monkeypatch.setenv("APP_ENVIRONMENT", environment)
    monkeypatch.setenv("DEV_DASHBOARD_BOOTSTRAP_ENABLED", "true")
    monkeypatch.setenv("DEV_DASHBOARD_BOOTSTRAP_PASSWORD", _FIXTURE_PASSWORD)
    if environment == "production":
        monkeypatch.setenv("APP_SECRET", "test-only-secret")
        monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")


@pytest.mark.parametrize("environment", ["test", "staging", "production"])
def test_settings_reject_bootstrap_outside_development(
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
) -> None:
    _settings_environment(monkeypatch, environment)

    with pytest.raises(ValidationError, match="allowed only in development"):
        Settings(_env_file=None)


def test_settings_require_a_password_when_bootstrap_is_enabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _settings_environment(monkeypatch, "development")
    monkeypatch.setenv("DEV_DASHBOARD_BOOTSTRAP_PASSWORD", "")

    with pytest.raises(ValidationError, match="must meet PASSWORD_MIN_LENGTH"):
        Settings(_env_file=None)


def test_bootstrap_request_requires_development_loopback_and_allowed_origin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "app_environment", "development")
    monkeypatch.setattr(settings, "dev_dashboard_bootstrap_enabled", True)
    monkeypatch.setattr(settings, "cors_allowed_origins", [_ORIGIN])

    def request(client_host: str, origin: str = _ORIGIN) -> Request:
        return Request(
            {
                "type": "http",
                "http_version": "1.1",
                "method": "POST",
                "scheme": "http",
                "path": "/api/v1/auth/development/bootstrap",
                "raw_path": b"/api/v1/auth/development/bootstrap",
                "query_string": b"",
                "headers": [(b"origin", origin.encode())],
                "client": (client_host, 12345),
                "server": ("127.0.0.1", 8001),
            }
        )

    require_development_bootstrap_request(request("127.0.0.1"))

    for rejected_request in (
        request("192.0.2.10"),
        request("127.0.0.1", "https://untrusted.example"),
    ):
        with pytest.raises(ResourceNotFoundException):
            require_development_bootstrap_request(rejected_request)

    monkeypatch.setattr(settings, "app_environment", "staging")
    with pytest.raises(ResourceNotFoundException):
        require_development_bootstrap_request(request("127.0.0.1"))


def test_bootstrap_route_establishes_a_regular_cookie_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.modules.auth.routes as auth_routes

    monkeypatch.setattr(settings, "app_environment", "development")
    monkeypatch.setattr(settings, "dev_dashboard_bootstrap_enabled", True)
    monkeypatch.setattr(settings, "dev_dashboard_bootstrap_password", SecretStr(_FIXTURE_PASSWORD))
    monkeypatch.setattr(settings, "cors_allowed_origins", [_ORIGIN])

    user_id = uuid4()
    user = User(
        id=user_id,
        email=DEVELOPMENT_ACCOUNT_EMAIL,
        normalized_email=DEVELOPMENT_ACCOUNT_EMAIL,
        full_name="SYNTH DEV Developer Fixture",
        status="active",
        is_active=True,
    )
    organization = Organization(
        id=uuid4(),
        name=DEVELOPMENT_ORGANIZATION_NAME,
        country_code="KE",
        currency_code="KES",
        timezone="Africa/Nairobi",
        status="active",
    )
    expires_at = datetime.now(UTC) + timedelta(hours=1)
    session = UserSession(
        id=uuid4(),
        user_id=user_id,
        session_hash="test-session-hash",
        expires_at=expires_at,
        absolute_expires_at=expires_at,
        session_type="browser",
    )

    app = create_app()

    async def override_db() -> AsyncGenerator[AsyncSession]:
        yield cast(AsyncSession, AsyncMock())

    app.dependency_overrides[get_db] = override_db
    monkeypatch.setattr(
        auth_routes,
        "ensure_development_workspace",
        AsyncMock(return_value=(user, organization)),
    )
    monkeypatch.setattr(
        auth_routes,
        "authenticate_account",
        AsyncMock(return_value=(user, session, "session-secret", "csrf-secret")),
    )
    monkeypatch.setattr(auth_routes, "enforce_auth_rate_limit", AsyncMock())

    logging.getLogger("httpx2").setLevel(logging.WARNING)
    with TestClient(
        app,
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 12345),
    ) as client:
        response = client.post(
            "/api/v1/auth/development/bootstrap",
            headers={"Origin": _ORIGIN},
        )

    assert response.status_code == 200
    assert response.json()["data"]["account"]["full_name"] == "SYNTH DEV Developer Fixture"
    assert response.json()["data"]["organizations"][0]["name"] == DEVELOPMENT_ORGANIZATION_NAME
    cookies = response.headers.get_list("set-cookie")
    assert any("openkundi_session=" in cookie and "httponly" in cookie.lower() for cookie in cookies)
    assert any("openkundi_csrf=" in cookie and "httponly" not in cookie.lower() for cookie in cookies)
    auth_routes.authenticate_account.assert_awaited_once()


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL development bootstrap tests",
)
def test_bootstrap_is_idempotent_and_opens_an_authorized_workspace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.modules.auth.routes as auth_routes

    monkeypatch.setattr(settings, "app_environment", "development")
    monkeypatch.setattr(settings, "dev_dashboard_bootstrap_enabled", True)
    monkeypatch.setattr(settings, "dev_dashboard_bootstrap_password", SecretStr(_FIXTURE_PASSWORD))
    monkeypatch.setattr(settings, "cors_allowed_origins", [_ORIGIN])

    app = create_app()
    engine = create_async_engine(TEST_DATABASE_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_db() -> AsyncGenerator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    monkeypatch.setattr(auth_routes, "enforce_auth_rate_limit", AsyncMock())
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    with TestClient(
        app,
        base_url="http://127.0.0.1",
        client=("127.0.0.2", 12345),
    ) as client:
        headers = {"Origin": _ORIGIN}
        first = client.post("/api/v1/auth/development/bootstrap", headers=headers)
        assert first.status_code == 200, first.text
        assert first.cookies.get(settings.session_cookie_name)
        assert first.cookies.get(settings.csrf_cookie_name)

        account = client.get("/api/v1/auth/session")
        assert account.status_code == 200
        assert account.json()["data"]["account"]["email"] == DEVELOPMENT_ACCOUNT_EMAIL
        assert account.json()["data"]["account"]["status"] == "active"

        organizations = client.get("/api/v1/me/organizations")
        assert organizations.status_code == 200
        organization_rows = organizations.json()["data"]
        assert len(organization_rows) == 1
        organization = organization_rows[0]
        assert organization["name"] == DEVELOPMENT_ORGANIZATION_NAME

        csrf_token = client.cookies.get(settings.csrf_cookie_name)
        selected = client.post(
            f"/api/v1/me/organizations/{organization['id']}/select",
            headers={**headers, settings.csrf_header_name: csrf_token},
        )
        assert selected.status_code == 200

        workspace = client.get(f"/api/v1/organizations/{organization['id']}")
        assert workspace.status_code == 200
        permissions = client.get(f"/api/v1/organizations/{organization['id']}/permissions")
        assert permissions.status_code == 200
        assert "memberships:read" in {item["key"] for item in permissions.json()["data"]}

        second = client.post("/api/v1/auth/development/bootstrap", headers=headers)
        assert second.status_code == 200, second.text
        assert second.json()["data"]["account"]["id"] == first.json()["data"]["account"]["id"]
        assert second.json()["data"]["organizations"][0]["id"] == organization["id"]

        user_id = first.json()["data"]["account"]["id"]
        async def fixture_record_counts() -> tuple[int, int, int]:
            async with session_factory() as db:
                return (
                    await db.scalar(
                        select(func.count()).select_from(EmailVerificationToken).where(
                            EmailVerificationToken.user_id == user_id
                        )
                    ),
                    await db.scalar(
                        select(func.count()).select_from(PolicyAcceptance).where(
                            PolicyAcceptance.user_id == user_id
                        )
                    ),
                    await db.scalar(
                        select(func.count()).select_from(Organization).where(
                            Organization.name == DEVELOPMENT_ORGANIZATION_NAME
                        )
                    ),
                )

        verification_count, acceptance_count, organization_count = asyncio.run(
            fixture_record_counts()
        )
        assert verification_count == 0
        assert acceptance_count == 0
        assert organization_count == 1

        monkeypatch.setattr(settings, "dev_dashboard_bootstrap_enabled", False)
        assert client.get("/api/v1/auth/session").status_code == 401

    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())
