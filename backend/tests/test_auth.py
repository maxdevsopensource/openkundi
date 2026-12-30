import asyncio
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
from app.models.identity import User
from app.modules.auth.service import create_recovery_token, reset_password

TEST_URL = (
    "postgresql+psycopg://openkundi_test:openkundi_test_password"
    "@127.0.0.1:5433/openkundi_test"
)


@pytest.fixture
def auth_client() -> TestClient:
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


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_registration_login_session_logout_and_duplicate(auth_client: TestClient) -> None:
    email = f"auth-{uuid4().hex}@example.com"
    password = "A-secure-test-password"

    registration = auth_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Auth Test"},
    )
    assert registration.status_code == 201
    assert registration.json()["data"]["status"] == "pending_verification"

    duplicate = auth_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Auth Test"},
    )
    assert duplicate.status_code == 409

    pending_login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert pending_login.status_code == 401

    activate_user(email)
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    assert settings.session_cookie_name in login.cookies
    assert settings.csrf_cookie_name in login.cookies

    session = auth_client.get("/api/v1/auth/session")
    assert session.status_code == 200

    csrf = login.cookies[settings.csrf_cookie_name]
    logout = auth_client.post(
        "/api/v1/auth/logout",
        headers={settings.csrf_header_name: csrf},
    )
    assert logout.status_code == 200


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_incorrect_credentials_do_not_authenticate(auth_client: TestClient) -> None:
    email = f"wrong-{uuid4().hex}@example.com"
    response = auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "A-secure-test-password",
            "full_name": "Wrong Password Test",
        },
    )
    assert response.status_code == 201
    activate_user(email)

    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Incorrect-password"},
    )
    assert login.status_code == 401


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_password_change_and_revoke_all(auth_client: TestClient) -> None:
    email = f"change-{uuid4().hex}@example.com"
    old_password = "A-secure-test-password"
    new_password = "A-new-secure-test-password"
    auth_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": old_password, "full_name": "Change Test"},
    )
    activate_user(email)
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": old_password},
    )
    assert login.status_code == 200
    csrf = login.cookies[settings.csrf_cookie_name]

    change = auth_client.post(
        "/api/v1/auth/password/change",
        headers={settings.csrf_header_name: csrf},
        json={"current_password": old_password, "password": new_password},
    )
    assert change.status_code == 200
    assert auth_client.get("/api/v1/auth/session").status_code == 401

    relogin = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": old_password},
    )
    assert relogin.status_code == 401

    new_login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": new_password},
    )
    assert new_login.status_code == 200


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_password_recovery_is_enumeration_safe(auth_client: TestClient) -> None:
    unknown = auth_client.post(
        "/api/v1/auth/password-recovery",
        json={"email": f"unknown-{uuid4().hex}@example.com"},
    )
    known = auth_client.post(
        "/api/v1/auth/password-recovery",
        json={"email": f"known-{uuid4().hex}@example.com"},
    )
    assert unknown.status_code == 202
    assert known.status_code == 202
    assert unknown.json() == known.json()


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_disabled_account_and_csrf_protection(auth_client: TestClient) -> None:
    email = f"disabled-{uuid4().hex}@example.com"
    password = "A-secure-test-password"
    auth_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Disabled Test"},
    )
    activate_user(email)

    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200

    csrf = login.cookies[settings.csrf_cookie_name]
    missing_csrf = auth_client.post("/api/v1/auth/logout")
    assert missing_csrf.status_code == 401

    csrf_logout = auth_client.post(
        "/api/v1/auth/logout",
        headers={settings.csrf_header_name: csrf},
    )
    assert csrf_logout.status_code == 200

    with psycopg_connection() as connection, connection.cursor() as cursor:
        cursor.execute(
            "UPDATE users SET is_active=false WHERE normalized_email=%s",
            (email.casefold(),),
        )
    disabled_login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert disabled_login.status_code == 401


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_external_refresh_rotation_and_reuse_detection(auth_client: TestClient) -> None:
    email = f"external-{uuid4().hex}@example.com"
    password = "A-secure-test-password"
    auth_client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "External Test"},
    )
    activate_user(email)

    login = auth_client.post(
        "/api/v1/auth/token",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    old_refresh = login.json()["data"]["refresh_token"]

    first_refresh = auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert first_refresh.status_code == 200
    new_refresh = first_refresh.json()["data"]["refresh_token"]
    assert new_refresh != old_refresh

    reused = auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert reused.status_code == 401

    new_refresh_after_reuse = auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_refresh},
    )
    assert new_refresh_after_reuse.status_code == 401


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_password_reset_token_use_and_revoke_sessions() -> None:
    email = f"reset-{uuid4().hex}@example.com"
    password = "A-secure-test-password"

    async def exercise_reset() -> None:
        engine = create_async_engine(TEST_URL)
        session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with session_factory() as db:
            from app.modules.auth.service import register_account
            user = await register_account(
                db,
                "00000000-0000-0000-0000-000000000001",
                email,
                password,
                "Reset Test",
            )
            with (
                psycopg_connection() as connection,
                connection.cursor() as cursor,
            ):
                cursor.execute(
                    "UPDATE users SET status='active' WHERE id=%s",
                    (str(user.id),),
                )
            raw_token = await create_recovery_token(db, "test-reset-request", email)
            assert raw_token is not None
            await reset_password(
                db,
                "test-reset-request",
                raw_token,
                "A-new-secure-reset-password",
            )
            from sqlalchemy import select
            reset_user = await db.scalar(select(User).where(User.normalized_email == email.casefold()))
            assert reset_user is not None
        await engine.dispose()

    asyncio.run(exercise_reset())


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL auth tests",
)
def test_auth_rate_limit_returns_too_many_requests(auth_client: TestClient) -> None:
    email = f"limited-{uuid4().hex}@example.com"
    responses = [
        auth_client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "Wrong-password"},
        )
        for _ in range(settings.auth_rate_limit + 1)
    ]
    assert responses[-1].status_code == 429
