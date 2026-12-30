import os
import subprocess
from datetime import date
from pathlib import Path

import psycopg
import pytest
from sqlalchemy import Numeric

from app.models import Base

TEST_ENV = {
    "POSTGRES_DB": "openkundi_test",
    "POSTGRES_USER": "openkundi_test",
    "POSTGRES_PASSWORD": "openkundi_test_password",
    "POSTGRES_HOST": "127.0.0.1",
    "POSTGRES_PORT": "5433",
    "REDIS_PASSWORD": "test-only",
}


def test_database_metadata_registers_approved_domains() -> None:
    table_names = set(Base.metadata.tables)

    required = {
        "users",
        "organizations",
        "organization_memberships",
        "permissions",
        "governance_structures",
        "members",
        "contribution_records",
        "financial_accounts",
        "journal_entries",
        "journal_lines",
        "approval_instances",
        "projects",
        "meetings",
        "documents",
        "audit_events",
        "notifications",
    }
    assert required <= table_names
    assert len(table_names) >= 90


def test_financial_models_use_fixed_precision() -> None:
    from app.models.finance import JournalLine, PaymentRequest
    from app.models.members import ContributionRecord

    debit_type = JournalLine.__table__.c.debit.type
    amount_type = PaymentRequest.__table__.c.amount.type

    assert ContributionRecord.__table__.c.amount.type.precision == 20
    assert ContributionRecord.__table__.c.accounting_date.type.python_type is date
    assert isinstance(debit_type, Numeric)
    assert debit_type.precision == 20
    assert debit_type.scale == 4
    assert isinstance(amount_type, Numeric)


def test_journal_line_tenant_relationship_exists() -> None:
    from app.models.finance import JournalLine

    foreign_keys = {
        tuple(fk.column.table.name for fk in constraint.elements)
        for constraint in JournalLine.__table__.foreign_key_constraints
    }
    assert any("journal_entries" in names for names in foreign_keys)


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL-specific tests",
)
def test_alembic_upgrade_and_downgrade() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    env = os.environ | TEST_ENV

    subprocess.run(
        ["uv", "run", "alembic", "downgrade", "base"],
        cwd=backend_dir,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL-specific tests",
)
def test_postgresql_rls_rejects_cross_tenant_insert() -> None:
    org_one = "30000000-0000-0000-0000-000000000001"
    org_two = "40000000-0000-0000-0000-000000000002"

    with psycopg.connect(
        host=TEST_ENV["POSTGRES_HOST"],
        port=int(TEST_ENV["POSTGRES_PORT"]),
        dbname=TEST_ENV["POSTGRES_DB"],
        user=TEST_ENV["POSTGRES_USER"],
        password=TEST_ENV["POSTGRES_PASSWORD"],
    ) as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO organizations (id,name,country_code,currency_code,timezone,status)
                VALUES
                (%s,'Org One','KE','KES','Africa/Nairobi','active'),
                (%s,'Org Two','KE','KES','Africa/Nairobi','active')
                ON CONFLICT (id) DO NOTHING
                """,
                (org_one, org_two),
            )
            cursor.execute("SELECT set_config('app.current_organization_id', %s, true)", (org_one,))
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                cursor.execute(
                    """
                    INSERT INTO members (organization_id,full_name,status)
                    VALUES (%s,'Cross Tenant Member','active')
                    """,
                    (org_two,),
                )


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL-specific tests",
)
def test_postgresql_journal_lines_are_immutable_when_posted() -> None:
    org_id = "50000000-0000-0000-0000-000000000005"

    with psycopg.connect(
        host=TEST_ENV["POSTGRES_HOST"],
        port=int(TEST_ENV["POSTGRES_PORT"]),
        dbname=TEST_ENV["POSTGRES_DB"],
        user=TEST_ENV["POSTGRES_USER"],
        password=TEST_ENV["POSTGRES_PASSWORD"],
    ) as connection, connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO organizations (id,name,country_code,currency_code,timezone,status)
                VALUES (%s,'Financial Org','KE','KES','Africa/Nairobi','active')
                ON CONFLICT (id) DO NOTHING
                """,
                (org_id,),
            )
            cursor.execute(
                """
                INSERT INTO financial_account_classifications (code,name,normal_balance)
                VALUES ('asset-test-db','Test Asset','debit')
                ON CONFLICT (code) DO NOTHING
                """,
            )
            cursor.execute("SELECT set_config('app.current_organization_id', %s, true)", (org_id,))
            cursor.execute(
                """
                INSERT INTO financial_accounts (organization_id,code,name,classification_id,currency,status)
                SELECT %s,'TEST-CASH-DB','Test Cash',id,'KES','active'
                FROM financial_account_classifications
                WHERE code='asset-test-db'
                ON CONFLICT (organization_id,code) DO NOTHING
                """,
                (org_id,),
            )
            cursor.execute(
                """
                INSERT INTO journal_entries (organization_id,accounting_date,description,status)
                VALUES (%s,CURRENT_DATE,'Posted test journal','posted')
                RETURNING id
                """,
                (org_id,),
            )
            entry_id = cursor.fetchone()[0]
            cursor.execute(
                """
                SELECT id FROM financial_accounts
                WHERE organization_id=%s AND code='TEST-CASH-DB'
                """,
                (org_id,),
            )
            account_id = cursor.fetchone()[0]
            cursor.execute(
                """
                INSERT INTO journal_lines (organization_id,journal_entry_id,account_id,debit,credit)
                VALUES (%s,%s,%s,100,0)
                """,
                (org_id, entry_id, account_id),
            )
            with pytest.raises(psycopg.errors.RaiseException, match="posted journal lines are immutable"):
                cursor.execute(
                    "UPDATE journal_lines SET debit=200 WHERE journal_entry_id=%s",
                    (entry_id,),
                )


@pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL-specific tests",
)
def test_finance_extension_tables_keep_forced_tenant_rls() -> None:
    with psycopg.connect(
        host=TEST_ENV["POSTGRES_HOST"],
        port=int(TEST_ENV["POSTGRES_PORT"]),
        dbname=TEST_ENV["POSTGRES_DB"],
        user=TEST_ENV["POSTGRES_USER"],
        password=TEST_ENV["POSTGRES_PASSWORD"],
    ) as connection, connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT relrowsecurity, relforcerowsecurity
            FROM pg_class
            WHERE oid = 'finance_settings'::regclass
            """
        )
        assert cursor.fetchone() == (True, True)
        cursor.execute(
            """
            SELECT policyname
            FROM pg_policies
            WHERE schemaname = 'public'
              AND tablename = 'finance_settings'
            """
        )
        assert cursor.fetchone() == ("openkundi_tenant_finance_settings",)
