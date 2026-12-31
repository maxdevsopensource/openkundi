from uuid import UUID, uuid5

from app.core.config import settings

_DEVELOPMENT_NAMESPACE = UUID("911c2398-6d56-48dd-99a4-68746e411f38")

DEVELOPMENT_ACCOUNT_ID = uuid5(_DEVELOPMENT_NAMESPACE, "developer-account")
DEVELOPMENT_ORGANIZATION_ID = uuid5(_DEVELOPMENT_NAMESPACE, "developer-organization")
DEVELOPMENT_ACCOUNT_EMAIL = "developer@dev.openkundi.test"
DEVELOPMENT_ACCOUNT_NAME = "SYNTH DEV Developer Fixture"
DEVELOPMENT_ORGANIZATION_NAME = "SYNTH DEV Local CBO Workspace"


def development_bootstrap_enabled() -> bool:
    return (
        settings.app_environment == "development"
        and settings.dev_dashboard_bootstrap_enabled
    )


def is_development_fixture_user(user_id: UUID) -> bool:
    return user_id == DEVELOPMENT_ACCOUNT_ID
