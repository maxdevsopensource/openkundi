from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client():
    app = create_app()

    @asynccontextmanager
    async def test_lifespan(test_app):
        yield

    app.router.lifespan_context = test_lifespan
    app.state.redis = type(
        "RedisStub",
        (),
        {"ping": AsyncMock(return_value=True)},
    )()
    connection = AsyncMock()
    connection.__aenter__ = AsyncMock(return_value=connection)
    connection.__aexit__ = AsyncMock(return_value=None)
    connection.execute = AsyncMock(return_value=None)
    engine_stub = SimpleNamespace(connect=lambda: connection)
    with (
        patch("app.api.v1.health.engine", engine_stub),
        TestClient(app) as test_client,
    ):
        yield test_client


def test_root_endpoint(client: TestClient):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "OpenKundi API"
    assert response.json()["status"] == "running"


def test_liveness_endpoint(client: TestClient):
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_readiness_endpoint(client: TestClient):
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ready"
    assert data["checks"]["database"] == "available"
    assert data["checks"]["redis"] == "available"
