"""Align invitation expiry with the UTC-aware model.

Revision ID: 7b3a9d1c4e62
Revises: 4f21c87a6d90
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "7b3a9d1c4e62"
down_revision: str | Sequence[str] | None = "4f21c87a6d90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column(
        "organization_invitations",
        "expires_at",
        type_=sa.DateTime(timezone=True),
        postgresql_using="expires_at AT TIME ZONE 'UTC'",
    )


def downgrade() -> None:
    op.alter_column(
        "organization_invitations",
        "expires_at",
        type_=sa.DateTime(timezone=False),
        postgresql_using="expires_at AT TIME ZONE 'UTC'",
    )
