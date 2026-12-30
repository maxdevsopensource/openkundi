import os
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


def register_and_login(client: TestClient, suffix: str) -> tuple[str, str]:
    email = f"notifications-{suffix}-{uuid4().hex}@example.com"
    password = "A-secure-test-password"
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Notification Test"},
    )
    assert registered.status_code == 201
    with psycopg.connect(
        host="127.0.0.1",
        port=5433,
        dbname="openkundi_test",
        user="openkundi_test",
        password="openkundi_test_password",
    ) as connection, connection.cursor() as cursor:
        cursor.execute(
            "UPDATE users SET status='active' WHERE normalized_email=%s",
            (email.casefold(),),
        )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return login.json()["data"]["account"]["id"], login.cookies[settings.csrf_cookie_name]


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL notification tests",
)
def test_notification_listing_is_account_scoped_and_paginated() -> None:
    app = create_app()
    engine = create_async_engine(TEST_URL)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as first_client, TestClient(app) as second_client:
            first_user_id, _ = register_and_login(first_client, "first")
            second_user_id, _ = register_and_login(second_client, "second")
            first_notification_id = uuid4()
            second_notification_id = uuid4()
            with psycopg.connect(
                host="127.0.0.1",
                port=5433,
                dbname="openkundi_test",
                user="openkundi_test",
                password="openkundi_test_password",
            ) as connection, connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO notifications
                        (id, user_id, title, body, payload, is_read, created_at, updated_at)
                    VALUES
                        (%s, %s, 'First account notice', 'Private to first', '{}'::jsonb, false, now(), now()),
                        (%s, %s, 'Second account notice', 'Private to second', '{}'::jsonb, false, now(), now())
                    """,
                    (
                        first_notification_id,
                        first_user_id,
                        second_notification_id,
                        second_user_id,
                    ),
                )

            first_page = first_client.get("/api/v1/me/notifications?page=1&page_size=1")
            assert first_page.status_code == 200
            assert [item["id"] for item in first_page.json()["data"]] == [str(first_notification_id)]
            assert first_page.json()["pagination"]["total"] == 1
            assert first_page.json()["pagination"]["total_pages"] == 1

            second_page = second_client.get("/api/v1/me/notifications")
            assert second_page.status_code == 200
            assert [item["id"] for item in second_page.json()["data"]] == [str(second_notification_id)]
    finally:
        app.dependency_overrides.clear()
        import asyncio

        asyncio.run(engine.dispose())
