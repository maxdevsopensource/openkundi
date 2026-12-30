import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


def test_application_factory_initializes_api_routing() -> None:
    app = create_app()

    assert isinstance(app, FastAPI)
    assert app.title == "OpenKundi API"
    with TestClient(app) as client:
        assert client.get("/api/v1/health/live").status_code == 200


def test_security_headers_and_request_correlation_id() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/", headers={"X-Request-ID": "test-request-123"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "test-request-123"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cross-Origin-Opener-Policy"] == "same-origin"


def test_cors_rejects_unapproved_origin() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/health/live",
            headers={"Origin": "https://unapproved.example"},
        )

    assert "access-control-allow-origin" not in response.headers


def test_cors_allows_explicit_origin() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/health/live",
            headers={"Origin": "http://localhost:3000"},
        )

    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_request_validation_uses_standard_error_envelope() -> None:
    app = create_app()

    @app.post("/api/v1/test-validation")
    async def test_validation(value: int) -> dict[str, bool]:
        return {"value": value > 0}

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/test-validation",
            json={"value": "not-an-integer"},
        )

    assert response.status_code == 422
    data = response.json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert data["error"]["request_id"]
    assert data["error"]["details"]


def test_missing_resource_uses_standard_error_envelope() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_production_requires_app_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_DB", "openkundi")
    monkeypatch.setenv("POSTGRES_USER", "openkundi_admin")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-only-password")
    monkeypatch.setenv("REDIS_PASSWORD", "test-only-password")
    monkeypatch.setenv("APP_ENVIRONMENT", "production")
    monkeypatch.delenv("APP_SECRET", raising=False)

    with pytest.raises(ValidationError, match="APP_SECRET is required in production"):
        Settings(_env_file=None)


def test_production_requires_secure_session_cookie(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_DB", "openkundi")
    monkeypatch.setenv("POSTGRES_USER", "openkundi_admin")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-only-password")
    monkeypatch.setenv("REDIS_PASSWORD", "test-only-password")
    monkeypatch.setenv("APP_ENVIRONMENT", "production")
    monkeypatch.setenv("APP_SECRET", "test-only-secret")
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")

    with pytest.raises(ValidationError, match="SESSION_COOKIE_SECURE must be true"):
        Settings(_env_file=None)
