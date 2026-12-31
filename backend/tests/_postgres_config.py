import os

from sqlalchemy.engine import URL

TEST_ENV = {
    "POSTGRES_DB": os.getenv("OPENKUNDI_TEST_POSTGRES_DB", "openkundi_test"),
    "POSTGRES_USER": os.getenv("OPENKUNDI_TEST_POSTGRES_USER", "openkundi_test"),
    "POSTGRES_PASSWORD": os.getenv(
        "OPENKUNDI_TEST_POSTGRES_PASSWORD",
        "openkundi_test_password",
    ),
    "POSTGRES_HOST": os.getenv("OPENKUNDI_TEST_POSTGRES_HOST", "127.0.0.1"),
    "POSTGRES_PORT": os.getenv("OPENKUNDI_TEST_POSTGRES_PORT", "5433"),
    "REDIS_PASSWORD": "test-only",
}

TEST_CONNECTION = {
    "host": TEST_ENV["POSTGRES_HOST"],
    "port": int(TEST_ENV["POSTGRES_PORT"]),
    "dbname": TEST_ENV["POSTGRES_DB"],
    "user": TEST_ENV["POSTGRES_USER"],
    "password": TEST_ENV["POSTGRES_PASSWORD"],
    "connect_timeout": 10,
}

TEST_DATABASE_URL = URL.create(
    "postgresql+psycopg",
    username=TEST_ENV["POSTGRES_USER"],
    password=TEST_ENV["POSTGRES_PASSWORD"],
    host=TEST_ENV["POSTGRES_HOST"],
    port=int(TEST_ENV["POSTGRES_PORT"]),
    database=TEST_ENV["POSTGRES_DB"],
)
