import asyncio
import os
from collections.abc import AsyncGenerator
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.authorization import get_effective_permissions
from app.core.config import settings
from app.core.exceptions import AuthenticationRequiredException
from app.db.session import get_db, set_actor_context, set_organization_context
from app.main import create_app

TEST_URL = (
    "postgresql+psycopg://openkundi_test:openkundi_test_password"
    "@127.0.0.1:5433/openkundi_test"
)


@pytest.fixture
def authorization_client() -> TestClient:
    app = create_app()
    engine = create_async_engine(TEST_URL)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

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


def register_and_login(
    client: TestClient,
    prefix: str,
    email: str | None = None,
) -> tuple[str, str, str]:
    email = email or f"authz-{prefix}-{uuid4().hex}@example.com"
    password = "A-secure-test-password"
    registration = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Authorization Test"},
    )
    assert registration.status_code == 201
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "UPDATE users SET status='active' WHERE normalized_email=%s",
            (email.casefold(),),
        )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    csrf_token = login.cookies[settings.csrf_cookie_name]
    return email, csrf_token, password


def create_organization(client: TestClient, csrf_token: str) -> dict:
    response = client.post(
        "/api/v1/organizations",
        headers={settings.csrf_header_name: csrf_token},
        json={
            "name": f"Authorization CBO {uuid4().hex}",
            "country_code": "KE",
            "currency_code": "KES",
            "timezone": "Africa/Nairobi",
        },
    )
    assert response.status_code == 201
    return response.json()["data"]


def invite_and_accept(
    admin_client: TestClient,
    csrf_token: str,
    organization_id: str,
    email: str,
    invitee_client: TestClient,
) -> tuple[str, str]:
    invitation = admin_client.post(
        f"/api/v1/organizations/{organization_id}/memberships/invitations",
        headers={settings.csrf_header_name: csrf_token},
        json={"email": email},
    )
    assert invitation.status_code == 201
    register_and_login(
        invitee_client,
        email.split("@")[0],
        email=email,
    )
    accepted = invitee_client.post(
        f"/api/v1/organizations/{organization_id}/memberships/invitations/"
        f"{invitation.json()['data']['id']}/accept",
        headers={
            settings.csrf_header_name: invitee_client.cookies[
                settings.csrf_cookie_name
            ]
        },
    )
    assert accepted.status_code == 200
    return accepted.json()["data"]["id"], email


def get_effective_permissions_sync(
    organization_id: str,
    user_id: str,
) -> set[str]:
    async def run() -> set[str]:
        engine = create_async_engine(TEST_URL)
        factory = async_sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        try:
            async with factory() as db:
                await set_actor_context(db, UUID(user_id))
                await set_organization_context(db, UUID(organization_id))
                return await get_effective_permissions(
                    db,
                    UUID(organization_id),
                    UUID(user_id),
                    allow_auditor=True,
                )
        finally:
            await engine.dispose()

    return asyncio.run(run())


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL authorization tests",
)
def test_role_permissions_are_enforced_and_revocation_is_immediate(
    authorization_client: TestClient,
) -> None:
    admin_email, admin_csrf, _ = register_and_login(
        authorization_client, "admin"
    )
    organization_data = create_organization(authorization_client, admin_csrf)
    organization_id = organization_data["organization"]["id"]

    catalog = authorization_client.get(
        f"/api/v1/organizations/{organization_id}/permission-catalog"
    )
    assert catalog.status_code == 200
    catalog_keys = {item["key"] for item in catalog.json()["data"]}
    assert "finance:approve" not in catalog_keys
    assert "roles:assign" in catalog_keys

    admin_roles = authorization_client.get(
        f"/api/v1/organizations/{organization_id}/roles"
    )
    assert admin_roles.status_code == 200
    roles = {role["name"]: role for role in admin_roles.json()["data"]}
    assert "Chairperson" not in roles
    assert "Secretary" not in roles
    assert "Treasurer" not in roles
    assert "Read-only Auditor" not in roles
    assert roles["Organization Administrator"]["role_type"] == "system"
    assert len(roles["Organization Administrator"]["permissions"]) == len(
        catalog_keys
    )

    csrf_required = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        json={"name": f"No CSRF {uuid4().hex}"},
    )
    assert csrf_required.status_code == 401

    invitee_client = TestClient(authorization_client.app)
    target_email = f"member-{uuid4().hex}@example.com"
    target_membership_id, _ = invite_and_accept(
        authorization_client,
        admin_csrf,
        organization_id,
        target_email,
        invitee_client,
    )
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM users WHERE normalized_email=%s",
            (target_email.casefold(),),
        )
        target_user_id = str(cursor.fetchone()[0])
        cursor.execute(
            "SELECT set_config('app.current_actor_id', %s, true)",
            (target_user_id,),
        )
        cursor.execute(
            "SELECT set_config('app.current_organization_id', %s, true)",
            (organization_id,),
        )
        cursor.execute(
            """
            INSERT INTO governance_structures (organization_id, name, status)
            VALUES (%s, 'Authorization Test Structure', 'active')
            RETURNING id
            """,
            (organization_id,),
        )
        structure_id = str(cursor.fetchone()[0])
        cursor.execute(
            """
            INSERT INTO governance_positions
                (organization_id, structure_id, name, status)
            VALUES (%s, %s, 'Chairperson', 'active')
            RETURNING id
            """,
            (organization_id, structure_id),
        )
        position_id = str(cursor.fetchone()[0])
        cursor.execute(
            """
            INSERT INTO governance_assignments
                (organization_id, position_id, membership_id, status, started_at)
            VALUES (%s, %s, %s, 'active', now())
            """,
            (organization_id, position_id, target_membership_id),
        )
    assert get_effective_permissions_sync(organization_id, target_user_id) == set()
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/memberships"
    ).status_code == 403

    membership_role = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "name": f"Membership reader {uuid4().hex}",
            "permission_keys": ["memberships:read"],
        },
    )
    role_reader_id = membership_role.json()["data"]["id"]
    role_reader_permissions = authorization_client.put(
        f"/api/v1/organizations/{organization_id}/roles/{role_reader_id}/permissions",
        headers={settings.csrf_header_name: admin_csrf},
        json={"permission_keys": ["memberships:read"]},
    )
    assert role_reader_permissions.status_code == 200

    role_manager = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "name": f"Role reader {uuid4().hex}",
            "permission_keys": ["roles:read"],
        },
    )
    role_reader_only_id = role_manager.json()["data"]["id"]
    assert authorization_client.put(
        f"/api/v1/organizations/{organization_id}/roles/"
        f"{role_reader_only_id}/permissions",
        headers={settings.csrf_header_name: admin_csrf},
        json={"permission_keys": ["roles:read"]},
    ).status_code == 200

    assignment_role = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "name": f"Assignment clerk {uuid4().hex}",
            "permission_keys": ["roles:assign"],
        },
    )
    assignment_role_id = assignment_role.json()["data"]["id"]
    assert authorization_client.put(
        f"/api/v1/organizations/{organization_id}/roles/{assignment_role_id}/permissions",
        headers={settings.csrf_header_name: admin_csrf},
        json={"permission_keys": ["roles:assign"]},
    ).status_code == 200

    # This management role can manage roles but cannot grant permissions it lacks.
    manager_role = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "name": f"Limited role manager {uuid4().hex}",
            "permission_keys": ["roles:update"],
        },
    )
    manager_role_id = manager_role.json()["data"]["id"]
    assert authorization_client.put(
        f"/api/v1/organizations/{organization_id}/roles/{manager_role_id}/permissions",
        headers={settings.csrf_header_name: admin_csrf},
        json={"permission_keys": ["roles:update"]},
    ).status_code == 200

    unauthorized_create = invitee_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        headers={
            settings.csrf_header_name: invitee_client.cookies[
                settings.csrf_cookie_name
            ]
        },
        json={"name": f"Denied role {uuid4().hex}"},
    )
    assert unauthorized_create.status_code == 403

    unauthorized_assignment = invitee_client.put(
        f"/api/v1/organizations/{organization_id}/memberships/"
        f"{target_membership_id}/roles",
        headers={
            settings.csrf_header_name: invitee_client.cookies[
                settings.csrf_cookie_name
            ]
        },
        json={"role_ids": []},
    )
    assert unauthorized_assignment.status_code == 403

    assignment = authorization_client.put(
        f"/api/v1/organizations/{organization_id}/memberships/"
        f"{target_membership_id}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "role_ids": [
                role_reader_id,
                role_reader_only_id,
                manager_role_id,
                assignment_role_id,
            ]
        },
    )
    assert assignment.status_code == 200
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/memberships"
    ).status_code == 200
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/roles"
    ).status_code == 200
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_actor_id', %s, true)",
            (target_user_id,),
        )
        cursor.execute(
            "SELECT set_config('app.current_organization_id', %s, true)",
            (organization_id,),
        )
        cursor.execute(
            """
            UPDATE organization_memberships
            SET status='suspended'
            WHERE organization_id=%s AND id=%s
            """,
            (organization_id, target_membership_id),
        )
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/roles"
    ).status_code == 401
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_actor_id', %s, true)",
            (target_user_id,),
        )
        cursor.execute(
            "SELECT set_config('app.current_organization_id', %s, true)",
            (organization_id,),
        )
        cursor.execute(
            """
            UPDATE organization_memberships
            SET status='active'
            WHERE organization_id=%s AND id=%s
            """,
            (organization_id, target_membership_id),
        )
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/roles"
    ).status_code == 200
    effective = invitee_client.get(
        f"/api/v1/organizations/{organization_id}/permissions"
    )
    assert effective.status_code == 200
    effective_keys = {item["key"] for item in effective.json()["data"]}
    assert {"memberships:read", "roles:read", "roles:update", "roles:assign"} <= effective_keys

    forbidden_grant = invitee_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        headers={
            settings.csrf_header_name: invitee_client.cookies[
                settings.csrf_cookie_name
            ]
        },
        json={
            "name": f"Escalation attempt {uuid4().hex}",
            "permission_keys": ["audit:read"],
        },
    )
    assert forbidden_grant.status_code == 403

    self_assignment = invitee_client.put(
        f"/api/v1/organizations/{organization_id}/memberships/"
        f"{target_membership_id}/roles",
        headers={
            settings.csrf_header_name: invitee_client.cookies[
                settings.csrf_cookie_name
            ]
        },
        json={"role_ids": [roles["Organization Administrator"]["id"]]},
    )
    assert self_assignment.status_code == 403

    role_permission_removal = authorization_client.put(
        f"/api/v1/organizations/{organization_id}/roles/"
        f"{role_reader_id}/permissions",
        headers={settings.csrf_header_name: admin_csrf},
        json={"permission_keys": []},
    )
    assert role_permission_removal.status_code == 200
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/memberships"
    ).status_code == 403
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/roles"
    ).status_code == 200

    revoke_assignment = authorization_client.put(
        f"/api/v1/organizations/{organization_id}/memberships/"
        f"{target_membership_id}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={"role_ids": []},
    )
    assert revoke_assignment.status_code == 200
    assert invitee_client.get(
        f"/api/v1/organizations/{organization_id}/roles"
    ).status_code == 403

    forged_permission = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "name": f"Forged role {uuid4().hex}",
            "permissions": ["roles:assign"],
        },
    )
    assert forged_permission.status_code == 422

    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM users WHERE normalized_email=%s",
            (admin_email.casefold(),),
        )
        admin_user_id = str(cursor.fetchone()[0])
        cursor.execute(
            "SELECT set_config('app.current_actor_id', %s, true)",
            (admin_user_id,),
        )
        cursor.execute(
            "SELECT set_config('app.current_organization_id', %s, true)",
            (organization_id,),
        )
        cursor.execute(
            """
            SELECT action FROM audit_events
            WHERE organization_id=%s AND actor_user_id=%s
              AND action='organization.membership.roles.replace'
            """,
            (organization_id, admin_user_id),
        )
        assert cursor.fetchone() is not None
        cursor.execute(
            """
            SELECT id FROM role_assignment_history
            WHERE organization_id=%s AND changed_by=%s
            LIMIT 1
            """,
            (organization_id, admin_user_id),
        )
        history_id = cursor.fetchone()[0]
        with pytest.raises(psycopg.errors.IntegrityConstraintViolation):
            cursor.execute(
                """
                UPDATE role_assignment_history
                SET action='tampered'
                WHERE id=%s AND organization_id=%s
                """,
                (history_id, organization_id),
            )


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL authorization tests",
)
def test_role_management_and_database_constraints_are_tenant_scoped(
    authorization_client: TestClient,
) -> None:
    _, admin_csrf, _ = register_and_login(authorization_client, "rls-admin")
    org_a = create_organization(authorization_client, admin_csrf)
    org_b = create_organization(authorization_client, admin_csrf)
    organization_a = org_a["organization"]["id"]
    organization_b = org_b["organization"]["id"]
    invitee_client = TestClient(authorization_client.app)
    membership_a, _ = invite_and_accept(
        authorization_client,
        admin_csrf,
        organization_a,
        f"cross-tenant-{uuid4().hex}@example.com",
        invitee_client,
    )

    roles_b_response = authorization_client.get(
        f"/api/v1/organizations/{organization_b}/roles"
    )
    assert roles_b_response.status_code == 200
    organization_b_role_id = roles_b_response.json()["data"][0]["id"]

    cross_tenant_assignment = authorization_client.put(
        f"/api/v1/organizations/{organization_a}/memberships/"
        f"{membership_a}/roles",
        headers={settings.csrf_header_name: admin_csrf},
        json={"role_ids": [organization_b_role_id]},
    )
    assert cross_tenant_assignment.status_code == 404

    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM users WHERE normalized_email LIKE 'authz-rls-admin-%@example.com' ORDER BY created_at DESC LIMIT 1"
        )
        actor_id = str(cursor.fetchone()[0])
        cursor.execute(
            "SELECT set_config('app.current_actor_id', %s, true)",
            (actor_id,),
        )
        cursor.execute(
            "SELECT set_config('app.current_organization_id', %s, true)",
            (organization_a,),
        )
        cursor.execute(
            "SELECT count(*) FROM organization_roles WHERE organization_id=%s",
            (organization_b,),
        )
        assert cursor.fetchone()[0] == 0
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            cursor.execute(
                """
                INSERT INTO organization_membership_roles
                    (organization_id, membership_id, role_id, status)
                VALUES (%s, %s, %s, 'active')
                """,
                (organization_a, membership_a, organization_b_role_id),
            )


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL authorization tests",
)
def test_auditor_assignments_are_narrow_expiring_and_revocable(
    authorization_client: TestClient,
) -> None:
    _, admin_csrf, _ = register_and_login(authorization_client, "auditor-admin")
    organization = create_organization(authorization_client, admin_csrf)
    organization_id = organization["organization"]["id"]

    outsider_client = TestClient(authorization_client.app)
    auditor_email, _, _ = register_and_login(outsider_client, "auditor")
    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM users WHERE normalized_email=%s",
            (auditor_email.casefold(),),
        )
        auditor_id = str(cursor.fetchone()[0])

    temporary = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/auditor-assignments",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "user_id": auditor_id,
            "assignment_type": "temporary",
            "expires_at": "2099-01-01T00:00:00Z",
        },
    )
    assert temporary.status_code == 201
    assignment_id = temporary.json()["data"]["id"]
    auditor_events = outsider_client.get(
        f"/api/v1/organizations/{organization_id}/audit-events"
    )
    assert auditor_events.status_code == 200
    assert outsider_client.get(
        f"/api/v1/organizations/{organization_id}/memberships"
    ).status_code == 401
    assert get_effective_permissions_sync(organization_id, auditor_id) == {
        "audit:read"
    }

    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_organization_id', %s, true)",
            (organization_id,),
        )
        cursor.execute(
            """
            UPDATE auditor_assignments
            SET expires_at=now() - interval '1 minute'
            WHERE id=%s AND organization_id=%s
            """,
            (assignment_id, organization_id),
        )
    with pytest.raises(AuthenticationRequiredException):
        get_effective_permissions_sync(organization_id, auditor_id)
    assert outsider_client.get(
        f"/api/v1/organizations/{organization_id}/audit-events"
    ).status_code == 401

    permanent = authorization_client.post(
        f"/api/v1/organizations/{organization_id}/auditor-assignments",
        headers={settings.csrf_header_name: admin_csrf},
        json={
            "user_id": auditor_id,
            "assignment_type": "permanent",
        },
    )
    assert permanent.status_code == 201
    permanent_id = permanent.json()["data"]["id"]
    assert get_effective_permissions_sync(organization_id, auditor_id) == {
        "audit:read"
    }
    assert outsider_client.get(
        f"/api/v1/organizations/{organization_id}/audit-events"
    ).status_code == 200

    revoked = authorization_client.delete(
        f"/api/v1/organizations/{organization_id}/auditor-assignments/"
        f"{permanent_id}",
        headers={settings.csrf_header_name: admin_csrf},
    )
    assert revoked.status_code == 200
    with pytest.raises(AuthenticationRequiredException):
        get_effective_permissions_sync(organization_id, auditor_id)
    assert outsider_client.get(
        f"/api/v1/organizations/{organization_id}/audit-events"
    ).status_code == 401
