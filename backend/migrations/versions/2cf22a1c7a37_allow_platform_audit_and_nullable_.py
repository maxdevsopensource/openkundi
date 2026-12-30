"""allow platform audit and nullable tenant records

Revision ID: 2cf22a1c7a37
Revises: 8dd2af3cb79c
Create Date: 2026-12-29 02:29:02.701420
"""

from collections.abc import Sequence

from alembic import op
from sqlalchemy import text

from app.models import Base

revision: str = '2cf22a1c7a37'
down_revision: str | Sequence[str] | None = '8dd2af3cb79c'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    for table_name, table in Base.metadata.tables.items():
        organization_column = table.c.get("organization_id")
        if organization_column is None:
            continue
        column_exists = bind.execute(text("""
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = :table_name
                  AND column_name = 'organization_id'
            )
        """), {"table_name": table_name}).scalar()
        if not column_exists:
            continue
        policy_name = f"openkundi_tenant_{table_name}"
        bind.execute(text(f'DROP POLICY IF EXISTS {policy_name} ON "{table_name}"'))
        if organization_column.nullable:
            predicate = """
                organization_id IS NULL
                OR organization_id = NULLIF(
                    current_setting('app.current_organization_id', true),
                    ''
                )::uuid
            """
        else:
            predicate = """
                organization_id = NULLIF(
                    current_setting('app.current_organization_id', true),
                    ''
                )::uuid
            """
        bind.execute(text(f'''
            CREATE POLICY {policy_name}
            ON "{table_name}"
            USING ({predicate})
            WITH CHECK ({predicate})
        '''))
        bind.execute(text(f'ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY'))
        bind.execute(text(f'ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY'))


def downgrade() -> None:
    bind = op.get_bind()
    for table_name, table in Base.metadata.tables.items():
        organization_column = table.c.get("organization_id")
        if organization_column is None:
            continue
        if table_name == "user_sessions":
            continue
        column_exists = bind.execute(text("""
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = :table_name
                  AND column_name = 'organization_id'
            )
        """), {"table_name": table_name}).scalar()
        if not column_exists:
            continue
        policy_name = f"openkundi_tenant_{table_name}"
        bind.execute(text(f'DROP POLICY IF EXISTS {policy_name} ON "{table_name}"'))
        predicate = """
            organization_id = NULLIF(
                current_setting('app.current_organization_id', true),
                ''
            )::uuid
        """
        bind.execute(text(f'''
            CREATE POLICY {policy_name}
            ON "{table_name}"
            USING ({predicate})
            WITH CHECK ({predicate})
        '''))
