import logging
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
def organization_client() -> TestClient:
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    app = create_app()
    engine = create_async_engine(TEST_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_db() -> AsyncGenerator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client


def psycopg_connection():
    return psycopg.connect(
        host="127.0.0.1",
        port=5433,
        dbname="openkundi_test",
        user="openkundi_test",
        password="openkundi_test_password",
    )


def activate_user(email: str) -> None:
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "UPDATE users SET status='active' WHERE normalized_email=%s",
            (email.casefold(),),
        )


def register_and_login(client: TestClient, suffix: str) -> tuple[str, str, str, dict]:
    email = f"org-{suffix}-{uuid4().hex}@example.com"
    password = "A-secure-test-password"
    registration = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Organization Test"},
    )
    assert registration.status_code == 201
    activate_user(email)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    csrf = login.cookies[settings.csrf_cookie_name]
    return email, password, csrf, login.cookies


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL organization tests",
)
def test_organization_registration_requires_auth_and_creates_admin_membership(
    organization_client: TestClient,
) -> None:
    payload = {
        "name": f"Test CBO {uuid4().hex}",
        "country_code": "KE",
        "currency_code": "KES",
        "timezone": "Africa/Nairobi",
    }
    unauthenticated = organization_client.post(
        "/api/v1/organizations",
        json=payload,
    )
    assert unauthenticated.status_code == 401

    _, _, csrf, _ = register_and_login(organization_client, "register")
    registered = organization_client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf},
        json=payload,
    )
    assert registered.status_code == 201
    data = registered.json()["data"]
    assert data["membership"]["status"] == "active"

    duplicate = organization_client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf},
        json=payload,
    )
    assert duplicate.status_code == 409


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL organization tests",
)
def test_workspace_listing_selection_and_unauthorized_switch(
    organization_client: TestClient,
) -> None:
    _, _, csrf, _ = register_and_login(organization_client, "workspace")
    first_payload = {
        "name": f"Workspace One {uuid4().hex}",
        "country_code": "KE",
        "currency_code": "KES",
        "timezone": "Africa/Nairobi",
    }
    second_payload = {
        "name": f"Workspace Two {uuid4().hex}",
        "country_code": "KE",
        "currency_code": "KES",
        "timezone": "Africa/Nairobi",
    }
    first = organization_client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf},
        json=first_payload,
    )
    second = organization_client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf},
        json=second_payload,
    )
    assert first.status_code == 201
    assert second.status_code == 201
    first_id = first.json()["data"]["organization"]["id"]
    second_id = second.json()["data"]["organization"]["id"]

    listing = organization_client.get("/api/v1/me/organizations")
    assert listing.status_code == 200
    listed_ids = {item["id"] for item in listing.json()["data"]}
    assert first_id in listed_ids
    assert second_id in listed_ids

    select_first = organization_client.post(
        f"/api/v1/me/organizations/{first_id}/select",
        headers={settings.csrf_header_name: csrf},
    )
    assert select_first.status_code == 200

    select_second = organization_client.post(
        f"/api/v1/me/organizations/{second_id}/select",
        headers={settings.csrf_header_name: csrf},
    )
    assert select_second.status_code == 200

    unauthorized = organization_client.post(
        "/api/v1/me/organizations/00000000-0000-0000-0000-000000000000/select",
        headers={settings.csrf_header_name: csrf},
    )
    assert unauthorized.status_code == 401


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL organization tests",
)
def test_non_member_cannot_access_organization(
    organization_client: TestClient,
) -> None:
    _, _, csrf, _ = register_and_login(organization_client, "owner")
    payload = {
        "name": f"Private CBO {uuid4().hex}",
        "country_code": "KE",
        "currency_code": "KES",
        "timezone": "Africa/Nairobi",
    }
    created = organization_client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf},
        json=payload,
    )
    assert created.status_code == 201
    organization_id = created.json()["data"]["organization"]["id"]

    outsider_client = organization_client.__class__(organization_client.app)
    _, _, _, _ = register_and_login(outsider_client, "outsider")
    response = outsider_client.get(
        f"/api/v1/organizations/{organization_id}",
    )
    assert response.status_code == 401


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL organization tests",
)
def test_suspended_membership_cannot_select_workspace(
    organization_client: TestClient,
) -> None:
    email, _, csrf, _ = register_and_login(organization_client, "suspended")
    payload = {
        "name": f"Suspended CBO {uuid4().hex}",
        "country_code": "KE",
        "currency_code": "KES",
        "timezone": "Africa/Nairobi",
    }
    created = organization_client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf},
        json=payload,
    )
    assert created.status_code == 201
    organization_id = created.json()["data"]["organization"]["id"]

    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_actor_id', %s, false)",
            (str(uuid4()),),
        )
        cursor.execute(
            "SELECT set_config('app.current_organization_id', %s, false)",
            (organization_id,),
        )
        cursor.execute(
            """
            UPDATE organization_memberships
            SET status='suspended'
            WHERE organization_id=%s
              AND user_id=(SELECT id FROM users WHERE normalized_email=%s)
            """,
            (organization_id, email.casefold()),
        )

    selected = organization_client.post(
        f"/api/v1/me/organizations/{organization_id}/select",
        headers={settings.csrf_header_name: csrf},
    )
    assert selected.status_code == 401


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL organization tests",
)
def test_postgresql_rls_rejects_cross_tenant_membership_visibility() -> None:
    org_a = "60000000-0000-0000-0000-000000000001"
    org_b = "70000000-0000-0000-0000-000000000002"
    user_id = str(uuid4())
    actor_id = str(uuid4())
    with psycopg_connection() as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO organizations (id,name,country_code,currency_code,timezone,status)
                VALUES
                (%s,'RLS Org A','KE','KES','Africa/Nairobi','active'),
                (%s,'RLS Org B','KE','KES','Africa/Nairobi','active')
                ON CONFLICT (id) DO NOTHING
                """,
                (org_a, org_b),
            )
            cursor.execute(
                """
                INSERT INTO users (id,email,normalized_email,full_name,status,is_active,password_hash)
                VALUES (%s,%s,%s,'RLS Test','active',true,'')
                ON CONFLICT (id) DO NOTHING
                """,
                (user_id, f"rls-{user_id}@example.com", f"rls-{user_id}@example.com"),
            )
            cursor.execute("SELECT set_config('app.current_actor_id', %s, false)", (actor_id,))
            cursor.execute("SELECT set_config('app.current_organization_id', %s, false)", (org_a,))
            cursor.execute(
                """
                INSERT INTO organization_memberships (organization_id,user_id,status)
                VALUES (%s,%s,'active')
                ON CONFLICT (organization_id,user_id) DO NOTHING
                """,
                (org_a, user_id),
            )
            cursor.execute("SELECT set_config('app.current_organization_id', %s, false)", (org_b,))
            cursor.execute(
                """
                INSERT INTO organization_memberships (organization_id,user_id,status)
                VALUES (%s,%s,'active')
                ON CONFLICT (organization_id,user_id) DO NOTHING
                """,
                (org_b, user_id),
            )
            cursor.execute("SELECT set_config('app.current_actor_id', %s, true)", (actor_id,))
            cursor.execute("SELECT set_config('app.current_organization_id', %s, true)", (org_a,))
            cursor.execute(
                "SELECT count(*) FROM organization_memberships WHERE organization_id=%s",
                (org_a,),
            )
            assert cursor.fetchone()[0] >= 1
            cursor.execute(
                "SELECT count(*) FROM organization_memberships WHERE organization_id=%s",
                (org_b,),
            )
            assert cursor.fetchone()[0] == 0
