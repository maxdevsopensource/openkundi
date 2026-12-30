import asyncio
import os
from collections.abc import AsyncGenerator
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.session import get_db
from app.main import create_app

TEST_URL = (
    "postgresql+psycopg://openkundi_test:openkundi_test_password"
    "@127.0.0.1:5433/openkundi_test"
)


@pytest.fixture
def governance_client() -> TestClient:
    app = create_app()
    engine = create_async_engine(TEST_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_db() -> AsyncGenerator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
    asyncio.run(engine.dispose())


def psycopg_connection() -> psycopg.Connection:
    return psycopg.connect(
        host="127.0.0.1",
        port=5433,
        dbname="openkundi_test",
        user="openkundi_test",
        password="openkundi_test_password",
    )


def register_login(client: TestClient, prefix: str) -> str:
    email = f"governance-{prefix}-{uuid4().hex}@example.com"
    password = "A-secure-test-password"
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Governance Test"},
    )
    assert registered.status_code == 201
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute("UPDATE users SET status='active' WHERE normalized_email=%s", (email.casefold(),))
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return login.cookies[settings.csrf_cookie_name]


def create_organization(client: TestClient, csrf: str) -> str:
    response = client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf},
        json={
            "name": f"Governance CBO {uuid4().hex}",
            "country_code": "KE",
            "currency_code": "KES",
            "timezone": "Africa/Nairobi",
        },
    )
    assert response.status_code == 201
    return response.json()["data"]["organization"]["id"]


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL governance tests",
)
def test_governance_structure_and_meeting_lifecycle(governance_client: TestClient) -> None:
    csrf = register_login(governance_client, "admin")
    organization_id = create_organization(governance_client, csrf)

    structure = governance_client.post(
        f"/api/v1/organizations/{organization_id}/governance/structures",
        headers={settings.csrf_header_name: csrf},
        json={"name": "CBO Governance Structure", "description": "Test structure"},
    )
    assert structure.status_code == 201
    structure_id = structure.json()["data"]["id"]

    body = governance_client.post(
        f"/api/v1/organizations/{organization_id}/governance/structures/{structure_id}/bodies",
        headers={settings.csrf_header_name: csrf},
        json={"name": "Executive Committee", "body_type": "committee"},
    )
    assert body.status_code == 201

    position = governance_client.post(
        f"/api/v1/organizations/{organization_id}/governance/structures/{structure_id}/positions",
        headers={settings.csrf_header_name: csrf},
        json={"name": "Chairperson", "position_type": "elected"},
    )
    assert position.status_code == 201

    meeting = governance_client.post(
        f"/api/v1/organizations/{organization_id}/meetings",
        headers={settings.csrf_header_name: csrf},
        json={
            "title": "Quarterly General Meeting",
            "meeting_type": "general",
            "starts_at": "2027-01-10T10:00:00Z",
            "meeting_method": "in_person",
        },
    )
    assert meeting.status_code == 201

    agenda = governance_client.put(
        f"/api/v1/organizations/{organization_id}/meetings/{meeting.json()['data']['id']}/agenda",
        headers={settings.csrf_header_name: csrf},
        json={"items": [{"title": "Approve annual plan", "description": "Review the plan"}]},
    )
    assert agenda.status_code == 200

    quorum = governance_client.post(
        f"/api/v1/organizations/{organization_id}/meetings/{meeting.json()['data']['id']}/quorum/evaluate",
        headers={settings.csrf_header_name: csrf},
        json={"minimum_count": 1, "eligibility_source": "active_members"},
    )
    assert quorum.status_code == 200
    assert quorum.json()["data"]["result"] in ("satisfied", "not_satisfied")


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL governance tests",
)
def test_governance_permission_revocation_blocks_mutation(governance_client: TestClient) -> None:
    admin_csrf = register_login(governance_client, "revocation-admin")
    organization_id = create_organization(governance_client, admin_csrf)

    member_email = f"governance-member-{uuid4().hex}@example.com"
    password = "A-secure-test-password"
    registered = governance_client.post(
        "/api/v1/auth/register",
        json={"email": member_email, "password": password, "full_name": "Member"},
    )
    assert registered.status_code == 201
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute("UPDATE users SET status='active' WHERE normalized_email=%s", (member_email.casefold(),))
    member_login = governance_client.post("/api/v1/auth/login", json={"email": member_email, "password": password})
    assert member_login.status_code == 200

    denied = governance_client.post(
        f"/api/v1/organizations/{organization_id}/governance/structures",
        headers={settings.csrf_header_name: member_login.cookies[settings.csrf_cookie_name]},
        json={"name": "Unauthorized Structure"},
    )
    assert denied.status_code in (401, 403)
