from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="OpenKundi API", validation_alias="APP_NAME")
    app_version: str = "0.1.0"
    app_environment: str = Field(
        default="development",
        pattern="^(development|test|staging|production)$",
    )
    debug: bool = Field(default=False, validation_alias="APP_DEBUG")
    secret_key: SecretStr | None = Field(default=None, validation_alias="APP_SECRET")

    api_v1_prefix: str = "/api/v1"
    cors_allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"],
        validation_alias="CORS_ALLOWED_ORIGINS",
    )
    trusted_hosts: list[str] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1", "testserver"],
        validation_alias="TRUSTED_HOSTS",
    )
    log_level: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    csrf_protection_ready: bool = Field(default=True, validation_alias="CSRF_PROTECTION_READY")
    session_cookie_httponly: bool = Field(default=True, validation_alias="SESSION_COOKIE_HTTPONLY")
    session_cookie_secure: bool = Field(default=False, validation_alias="SESSION_COOKIE_SECURE")
    session_cookie_samesite: str = Field(
        default="lax",
        pattern="^(lax|strict|none)$",
        validation_alias="SESSION_COOKIE_SAMESITE",
    )
    session_cookie_name: str = Field(default="openkundi_session", validation_alias="SESSION_COOKIE_NAME")
    csrf_cookie_name: str = Field(default="openkundi_csrf", validation_alias="CSRF_COOKIE_NAME")
    csrf_header_name: str = "X-CSRF-Token"
    session_idle_minutes: int = Field(default=30, validation_alias="SESSION_IDLE_MINUTES")
    session_absolute_hours: int = Field(default=12, validation_alias="SESSION_ABSOLUTE_HOURS")
    password_min_length: int = Field(default=12, validation_alias="PASSWORD_MIN_LENGTH")
    password_recovery_minutes: int = Field(default=60, validation_alias="PASSWORD_RECOVERY_MINUTES")
    external_access_minutes: int = Field(default=15, validation_alias="EXTERNAL_ACCESS_MINUTES")
    external_refresh_days: int = Field(default=30, validation_alias="EXTERNAL_REFRESH_DAYS")
    auth_rate_limit: int = Field(default=5, validation_alias="AUTH_RATE_LIMIT")
    auth_rate_window_seconds: int = Field(default=300, validation_alias="AUTH_RATE_WINDOW_SECONDS")
    dev_dashboard_bootstrap_enabled: bool = Field(
        default=False,
        validation_alias="DEV_DASHBOARD_BOOTSTRAP_ENABLED",
    )
    dev_dashboard_bootstrap_password: SecretStr | None = Field(
        default=None,
        validation_alias="DEV_DASHBOARD_BOOTSTRAP_PASSWORD",
    )

    postgres_db: str = Field(validation_alias="POSTGRES_DB")
    postgres_user: str = Field(validation_alias="POSTGRES_USER")
    postgres_password: SecretStr = Field(validation_alias="POSTGRES_PASSWORD")

    postgres_host: str = Field(default="127.0.0.1", validation_alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, validation_alias="POSTGRES_PORT")

    redis_host: str = Field(default="127.0.0.1", validation_alias="REDIS_HOST")
    redis_port: int = Field(default=6380, validation_alias="REDIS_PORT")
    redis_password: SecretStr = Field(validation_alias="REDIS_PASSWORD")

    @field_validator("cors_allowed_origins", "trusted_hosts", mode="before")
    @classmethod
    def parse_csv_list(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def validate_environment(self) -> "Settings":
        if self.app_environment == "production":
            if self.secret_key is None or not self.secret_key.get_secret_value():
                raise ValueError("APP_SECRET is required in production")
            if not self.session_cookie_secure:
                raise ValueError("SESSION_COOKIE_SECURE must be true in production")
            if self.session_cookie_samesite == "none" and not self.session_cookie_secure:
                raise ValueError("Secure session cookies are required for SameSite=None")
        if self.dev_dashboard_bootstrap_enabled:
            if self.app_environment != "development":
                raise ValueError(
                    "DEV_DASHBOARD_BOOTSTRAP_ENABLED is allowed only in development"
                )
            password = self.dev_dashboard_bootstrap_password
            if (
                password is None
                or len(password.get_secret_value()) < self.password_min_length
            ):
                raise ValueError(
                    "DEV_DASHBOARD_BOOTSTRAP_PASSWORD must meet PASSWORD_MIN_LENGTH "
                    "when dashboard bootstrap is enabled"
                )
        return self

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )

    @property
    def redis_url(self) -> str:
        password = quote(
            self.redis_password.get_secret_value(),
            safe="",
        )
        return f"redis://:{password}@{self.redis_host}:{self.redis_port}/0"


@lru_cache
def get_settings() -> Settings:
    return Settings.model_validate({})


settings = get_settings()
