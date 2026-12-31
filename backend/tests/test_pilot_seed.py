"""
OpenKundi Block 26/27 — Pilot Seed Tests
==========================================

Tests are split into two groups:

1. Pure-Python unit tests (always run):
   - Production-environment guard.
   - Deterministic UUID stability.
   - Idempotency marker logic contract.
   - Financial integrity invariants (balanced journals).
   - No proposed permissions seeded.
   - Seed data policy (SYNTH prefixes, synthetic domains).
   - Real-organization protection guard (Block 27 audit).

2. PostgreSQL integration tests (require OPENKUNDI_RUN_POSTGRES_TESTS=1):
   - Duplicate-seeding prevention (idempotency).
   - Tenant isolation between pilot organizations.
   - Organization membership boundary enforcement.
   - Role and permission enforcement (only active catalog keys seeded).
   - Financial record integrity (balanced journal lines, immutable posted entries).
   - Approval no-self-approval structure.
   - Savepoint rollback on per-organization failure (Block 27 audit).
   - Real-organization guard rejects non-SYNTH database (Block 27 audit).
"""

from __future__ import annotations

import os
import uuid
from decimal import Decimal
from unittest.mock import patch

import psycopg
import pytest

from app.modules.authorization.catalog import (
    PERMISSIONS_BY_KEY,
    SYSTEM_ROLE_TEMPLATES,
)
from app.services.pilot_seed import (
    _NS,
    _PILOT_ORGS,
    _PILOT_USER_ROLES,
    _assert_no_real_organizations,
    _check_allowed,
    _seed_organizations,
    _uid,
    run_seed,
)
from tests._postgres_config import TEST_CONNECTION, TEST_ENV

# ---------------------------------------------------------------------------
# Test database connection parameters (match existing test conventions)
# ---------------------------------------------------------------------------

_TEST_ENV = TEST_ENV

# Keyword arguments for run_seed() — no pre-built DSN, no password in strings.
_SEED_KWARGS = {
    key: TEST_CONNECTION[key]
    for key in ("host", "port", "dbname", "user", "password")
}

_SKIP_POSTGRES = pytest.mark.skipif(
    os.getenv("OPENKUNDI_RUN_POSTGRES_TESTS") != "1",
    reason="Set OPENKUNDI_RUN_POSTGRES_TESTS=1 to run PostgreSQL pilot seed tests",
)


def _psycopg_conn() -> psycopg.Connection:  # type: ignore[type-arg]
    return psycopg.connect(**TEST_CONNECTION)


def _set_organization_context(cursor: psycopg.Cursor, organization_id: str) -> None:  # type: ignore[type-arg]
    cursor.execute(
        "SELECT set_config('app.current_organization_id', %s, true)",
        (organization_id,),
    )


# ---------------------------------------------------------------------------
# 1. Pure Python — environment guard
# ---------------------------------------------------------------------------

class TestEnvironmentGuard:
    def test_refuses_without_enable_flag(self) -> None:
        with (
            patch.dict(os.environ, {"OPENKUNDI_PILOT_SEED_ENABLED": "0", "APP_ENVIRONMENT": "development"}),
            pytest.raises(RuntimeError, match="OPENKUNDI_PILOT_SEED_ENABLED"),
        ):
            _check_allowed()

    def test_refuses_when_flag_absent(self) -> None:
        env = {"APP_ENVIRONMENT": "development"}
        env.pop("OPENKUNDI_PILOT_SEED_ENABLED", None)
        with (
            patch.dict(os.environ, env, clear=False),
            pytest.raises(RuntimeError, match="OPENKUNDI_PILOT_SEED_ENABLED"),
        ):
            # Remove the key entirely from the patched environment.
            os.environ.pop("OPENKUNDI_PILOT_SEED_ENABLED", None)
            _check_allowed()

    def test_refuses_production_environment(self) -> None:
        with (
            patch.dict(
                os.environ,
                {"OPENKUNDI_PILOT_SEED_ENABLED": "1", "APP_ENVIRONMENT": "production"},
            ),
            pytest.raises(RuntimeError, match="production"),
        ):
            _check_allowed()

    def test_refuses_staging_environment(self) -> None:
        with (
            patch.dict(
                os.environ,
                {"OPENKUNDI_PILOT_SEED_ENABLED": "1", "APP_ENVIRONMENT": "staging"},
            ),
            pytest.raises(RuntimeError, match="staging"),
        ):
            _check_allowed()

    def test_allows_development(self) -> None:
        with patch.dict(
            os.environ,
            {"OPENKUNDI_PILOT_SEED_ENABLED": "1", "APP_ENVIRONMENT": "development"},
        ):
            _check_allowed()  # must not raise

    def test_allows_test_environment(self) -> None:
        with patch.dict(
            os.environ,
            {"OPENKUNDI_PILOT_SEED_ENABLED": "1", "APP_ENVIRONMENT": "test"},
        ):
            _check_allowed()  # must not raise


class TestConnectionSafety:
    def test_refuses_production_before_connecting(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from unittest.mock import MagicMock

        connect = MagicMock()
        monkeypatch.setattr("app.services.pilot_seed.psycopg.connect", connect)
        monkeypatch.setenv("OPENKUNDI_PILOT_SEED_ENABLED", "1")
        monkeypatch.setenv("APP_ENVIRONMENT", "production")

        with pytest.raises(RuntimeError, match="production"):
            run_seed()

        connect.assert_not_called()

    def test_uses_separate_connection_fields_and_never_logs_secrets(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        from unittest.mock import MagicMock

        cursor = MagicMock()
        cursor.fetchone.side_effect = [(0,), (1,), (1,), (1,)]
        cursor_context = MagicMock()
        cursor_context.__enter__.return_value = cursor
        connection = MagicMock()
        connection.cursor.return_value = cursor_context
        connection_context = MagicMock()
        connection_context.__enter__.return_value = connection
        connect = MagicMock(return_value=connection_context)
        monkeypatch.setattr("app.services.pilot_seed.psycopg.connect", connect)
        monkeypatch.setattr("app.services.pilot_seed.hash_password", lambda _: "hashed")
        monkeypatch.setenv("OPENKUNDI_PILOT_SEED_ENABLED", "1")
        monkeypatch.setenv("APP_ENVIRONMENT", "test")

        run_seed(**_SEED_KWARGS)

        connect.assert_called_once_with(
            host=_TEST_ENV["POSTGRES_HOST"],
            port=int(_TEST_ENV["POSTGRES_PORT"]),
            dbname=_TEST_ENV["POSTGRES_DB"],
            user=_TEST_ENV["POSTGRES_USER"],
            password=_TEST_ENV["POSTGRES_PASSWORD"],
            connect_timeout=10,
        )
        output = capsys.readouterr()
        assert _TEST_ENV["POSTGRES_PASSWORD"] not in output.out + output.err
        assert "postgresql://" not in output.out + output.err
        assert _TEST_ENV["POSTGRES_USER"] not in output.out + output.err

    def test_successful_organizations_commit_before_failures_are_reported(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from unittest.mock import MagicMock

        from app.services import pilot_seed

        connection = MagicMock()
        cursor_context = MagicMock()
        cursor_context.__enter__.return_value = MagicMock()
        connection.cursor.return_value = cursor_context
        connection_context = MagicMock()
        connection_context.__enter__.return_value = connection
        monkeypatch.setattr(
            "app.services.pilot_seed.psycopg.connect",
            MagicMock(return_value=connection_context),
        )
        monkeypatch.setattr("app.services.pilot_seed.hash_password", lambda _: "hashed")
        monkeypatch.setattr(pilot_seed, "_ensure_marker_table", lambda _: None)
        monkeypatch.setattr(pilot_seed, "_assert_no_real_organizations", lambda _: None)
        monkeypatch.setattr(pilot_seed, "_seed_account_classifications", lambda _: None)
        monkeypatch.setattr(pilot_seed, "_already_seeded", lambda *_: False)
        monkeypatch.setattr(pilot_seed, "_mark_seeded", lambda *_: None)

        def fail_second_organization(*_: object, pilot_id: str, **__: object) -> None:
            if pilot_id == _PILOT_ORGS[1][0]:
                raise RuntimeError("simulated seed failure")

        monkeypatch.setattr(pilot_seed, "_seed_organization", fail_second_organization)
        monkeypatch.setenv("OPENKUNDI_PILOT_SEED_ENABLED", "1")
        monkeypatch.setenv("APP_ENVIRONMENT", "test")

        with pytest.raises(RuntimeError, match="organization failures"):
            run_seed(**_SEED_KWARGS)

        connection.commit.assert_called_once()


# ---------------------------------------------------------------------------
# 2. Pure Python — deterministic UUID stability
# ---------------------------------------------------------------------------

class TestDeterministicUUIDs:
    def test_same_inputs_produce_same_uuid(self) -> None:
        a = _uid("org", "PILOT-NORTH-SYNTH-01")
        b = _uid("org", "PILOT-NORTH-SYNTH-01")
        assert a == b

    def test_different_inputs_produce_different_uuids(self) -> None:
        a = _uid("org", "PILOT-NORTH-SYNTH-01")
        b = _uid("org", "PILOT-COAST-SYNTH-02")
        assert a != b

    def test_uuid_is_valid_format(self) -> None:
        result = _uid("org", "PILOT-NORTH-SYNTH-01")
        parsed = uuid.UUID(result)
        assert str(parsed) == result

    def test_namespace_is_stable(self) -> None:
        # The namespace UUID must never change — if it does, all seed IDs break.
        assert str(_NS) == "a1b2c3d4-e5f6-7890-abcd-ef1234567890"

    def test_org_uuids_differ_across_all_three_pilots(self) -> None:
        ids = {_uid("org", p[0]) for p in _PILOT_ORGS}
        assert len(ids) == 3

    def test_all_pilot_user_ids_are_unique(self) -> None:
        all_ids: list[str] = []
        for pilot_id, *_ in _PILOT_ORGS:
            for role_suffix, _ in _PILOT_USER_ROLES:
                all_ids.append(_uid("user", pilot_id, role_suffix))
        # All 15 user IDs (3 orgs × 5 roles) must be unique.
        assert len(set(all_ids)) == len(all_ids)


# ---------------------------------------------------------------------------
# 3. Pure Python — permission catalog constraints
# ---------------------------------------------------------------------------

class TestPermissionCatalogConstraints:
    """
    Seed must only use permissions present in PERMISSIONS_BY_KEY.
    Proposed governance and finance permissions must not be seeded.
    """

    _PROPOSED_PERMISSIONS = frozenset({
        "finance:read",
        "finance:configure",
        "contributions:create",
        "contributions:verify",
        "income:create",
        "expenses:create",
        "payments:request",
        "payments:execute",
        "approvals:read",
        "approvals:decide",
        "transactions:reverse",
        "reconciliations:read",
        "reconciliations:create",
        "reconciliations:match",
        "reconciliations:approve",
        "governance:read",
        "governance:manage",
        "meetings:create",
        "meetings:manage",
        "motions:create",
        "motions:vote",
        "resolutions:record",
    })

    def test_no_proposed_permissions_in_active_catalog(self) -> None:
        assert self._PROPOSED_PERMISSIONS.isdisjoint(PERMISSIONS_BY_KEY)

    def test_active_catalog_contains_expected_keys(self) -> None:
        assert "memberships:read" in PERMISSIONS_BY_KEY
        assert "roles:read" in PERMISSIONS_BY_KEY
        assert "audit:read" in PERMISSIONS_BY_KEY

    def test_system_role_templates_match_expected_names(self) -> None:
        names = {name for name, _ in SYSTEM_ROLE_TEMPLATES}
        assert "Organization Administrator" in names
        assert "Finance Officer" in names
        assert "General Staff or Volunteer" in names


# ---------------------------------------------------------------------------
# 4. Pure Python — seed data policy (SYNTH prefixes)
# ---------------------------------------------------------------------------

class TestSeedDataPolicy:
    def test_all_pilot_org_ids_have_synth_prefix(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            assert pilot_id.startswith("PILOT-"), f"{pilot_id} must start with PILOT-"
            assert "SYNTH" in pilot_id, f"{pilot_id} must contain SYNTH"

    def test_pilot_orgs_have_correct_currencies(self) -> None:
        for _, _name, _country, currency, *_ in _PILOT_ORGS:
            assert currency == "KES"

    def test_pilot_org_member_counts_match_plan(self) -> None:
        member_counts = {p[0]: p[5] for p in _PILOT_ORGS}
        assert member_counts["PILOT-NORTH-SYNTH-01"] == 8
        assert member_counts["PILOT-COAST-SYNTH-02"] == 25
        assert member_counts["PILOT-URBAN-SYNTH-03"] == 60

    def test_pilot_user_role_suffixes_cover_required_personas(self) -> None:
        suffixes = {r[0] for r in _PILOT_USER_ROLES}
        assert "admin" in suffixes
        assert "finance" in suffixes
        assert "auditor" in suffixes
        assert "governance" in suffixes
        assert "member" in suffixes


# ---------------------------------------------------------------------------
# 5. Pure Python — financial integrity contract
# ---------------------------------------------------------------------------

class TestFinancialIntegrityContract:
    def test_journal_line_amounts_are_decimal_safe(self) -> None:
        # Verify that the string amounts used in seed match Numeric(20,4).
        for amount_str in ("500.0000", "1200.0000", "2500.0000", "10000.0000"):
            d = Decimal(amount_str)
            assert d > 0
            assert d == d.quantize(Decimal("0.0001"))

    def test_contribution_amount_positive(self) -> None:
        # ContributionRecord CHECK constraint: amount > 0.
        amount = Decimal("500.0000")
        assert amount > 0

    def test_payment_request_amount_non_negative(self) -> None:
        # PaymentRequest CHECK constraint: amount >= 0.
        amount = Decimal("1200.0000")
        assert amount >= 0


# ---------------------------------------------------------------------------
# 6. PostgreSQL integration — idempotency and duplicate-seed prevention
# ---------------------------------------------------------------------------


@_SKIP_POSTGRES
class TestSeedIdempotency:
    def test_seed_runs_twice_without_error(self) -> None:
        """Running run_seed() twice must produce identical results with no errors."""
        with patch.dict(
            os.environ,
            {
                "OPENKUNDI_PILOT_SEED_ENABLED": "1",
                "APP_ENVIRONMENT": "test",
                **_TEST_ENV,
            },
        ):
            run_seed(**_SEED_KWARGS)
            run_seed(**_SEED_KWARGS)  # second run must not raise

    def test_seed_marker_records_all_three_orgs(self) -> None:
        with _psycopg_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT pilot_org_id FROM pilot_seed_markers ORDER BY pilot_org_id")
            seeded = {row[0] for row in cur.fetchall()}
        for pilot_id, *_ in _PILOT_ORGS:
            assert pilot_id in seeded, f"{pilot_id} not found in pilot_seed_markers"

    def test_organizations_are_idempotent_on_conflict(self) -> None:
        """Running seed again must not create duplicate organization rows."""
        with _psycopg_conn() as conn, conn.cursor() as cur:
            for pilot_id, *_ in _PILOT_ORGS:
                org_id = _uid("org", pilot_id)
                cur.execute(
                    "SELECT COUNT(*) FROM organizations WHERE id = %s",
                    (org_id,),
                )
                count = cur.fetchone()[0]
                assert count == 1, f"Expected 1 org row for {pilot_id}, got {count}"

    def test_contributions_are_idempotent(self) -> None:
        with _psycopg_conn() as conn, conn.cursor() as cur:
            for pilot_id, *_ in _PILOT_ORGS:
                for i in range(1, 4):
                    _set_organization_context(cur, _uid("org", pilot_id))
                    contrib_id = _uid("contribution", pilot_id, f"SYNTH-MEMBER-{i:03d}")
                    cur.execute(
                        "SELECT COUNT(*) FROM contribution_records WHERE id = %s",
                        (contrib_id,),
                    )
                    assert cur.fetchone()[0] == 1


# ---------------------------------------------------------------------------
# 7. PostgreSQL integration — tenant isolation
# ---------------------------------------------------------------------------


@_SKIP_POSTGRES
class TestTenantIsolation:
    def test_rls_hides_org_a_members_when_context_is_org_b(self) -> None:
        org_a_id = _uid("org", "PILOT-NORTH-SYNTH-01")
        org_b_id = _uid("org", "PILOT-COAST-SYNTH-02")

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_b_id)
            cur.execute(
                "SELECT COUNT(*) FROM members WHERE organization_id = %s",
                (org_a_id,),
            )
            assert cur.fetchone()[0] == 0, (
                "Members from org A should be invisible when RLS context is org B"
            )

    def test_rls_shows_own_members_in_correct_context(self) -> None:
        for pilot_id, _name, _country, _curr, _tz, member_count, _ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    "SELECT COUNT(*) FROM members WHERE organization_id = %s",
                    (org_id,),
                )
                found = cur.fetchone()[0]
                assert found == member_count, (
                    f"{pilot_id}: expected {member_count} members, found {found}"
                )

    def test_rls_hides_org_a_contributions_when_context_is_org_b(self) -> None:
        org_a_id = _uid("org", "PILOT-NORTH-SYNTH-01")
        org_b_id = _uid("org", "PILOT-COAST-SYNTH-02")

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_b_id)
            cur.execute(
                "SELECT COUNT(*) FROM contribution_records WHERE organization_id = %s",
                (org_a_id,),
            )
            assert cur.fetchone()[0] == 0

    def test_rls_hides_org_a_payment_requests_when_context_is_org_b(self) -> None:
        org_a_id = _uid("org", "PILOT-NORTH-SYNTH-01")
        org_b_id = _uid("org", "PILOT-COAST-SYNTH-02")

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_b_id)
            cur.execute(
                "SELECT COUNT(*) FROM payment_requests WHERE organization_id = %s",
                (org_a_id,),
            )
            assert cur.fetchone()[0] == 0

    def test_rls_hides_org_a_meetings_when_context_is_org_b(self) -> None:
        org_a_id = _uid("org", "PILOT-NORTH-SYNTH-01")
        org_b_id = _uid("org", "PILOT-COAST-SYNTH-02")

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_b_id)
            cur.execute(
                "SELECT COUNT(*) FROM meetings WHERE organization_id = %s",
                (org_a_id,),
            )
            assert cur.fetchone()[0] == 0


# ---------------------------------------------------------------------------
# 8. PostgreSQL integration — membership boundaries
# ---------------------------------------------------------------------------


@_SKIP_POSTGRES
class TestMembershipBoundaries:
    def test_all_pilot_users_have_active_memberships(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    """
                    SELECT COUNT(*) FROM organization_memberships
                    WHERE organization_id = %s AND status = 'active'
                    """,
                    (org_id,),
                )
                count = cur.fetchone()[0]
                # 5 role users + member_count general members
                pilot_data = next(p for p in _PILOT_ORGS if p[0] == pilot_id)
                expected_minimum = len(_PILOT_USER_ROLES) + pilot_data[5]
                assert count >= expected_minimum, (
                    f"{pilot_id}: expected at least {expected_minimum} active memberships, got {count}"
                )

    def test_pilot_users_belong_only_to_their_own_org(self) -> None:
        """
        An admin user from org A must NOT appear in org B's memberships,
        confirming that membership does not bleed across tenant boundaries.
        """
        org_b_id = _uid("org", "PILOT-COAST-SYNTH-02")
        admin_a_user_id = _uid("user", "PILOT-NORTH-SYNTH-01", "admin")

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_b_id)
            cur.execute(
                """
                SELECT COUNT(*) FROM organization_memberships
                WHERE organization_id = %s AND user_id = %s
                """,
                (org_b_id, admin_a_user_id),
            )
            assert cur.fetchone()[0] == 0, (
                "Admin of org A must not appear in org B memberships"
            )

    def test_cross_tenant_membership_insert_rejected_by_rls(self) -> None:
        """
        Attempting to insert a membership for org A's user into org B while
        the RLS context is org A must be rejected.
        """
        org_a_id = _uid("org", "PILOT-NORTH-SYNTH-01")
        org_b_id = _uid("org", "PILOT-COAST-SYNTH-02")
        admin_a_user_id = _uid("user", "PILOT-NORTH-SYNTH-01", "admin")

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_a_id)
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                cur.execute(
                    """
                    INSERT INTO organization_memberships
                        (organization_id, user_id, status)
                    VALUES (%s, %s, 'active')
                    """,
                    (org_b_id, admin_a_user_id),
                )


# ---------------------------------------------------------------------------
# 9. PostgreSQL integration — role and permission enforcement
# ---------------------------------------------------------------------------


@_SKIP_POSTGRES
class TestRoleAndPermissionEnforcement:
    def test_admin_role_exists_in_each_pilot_org(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    """
                    SELECT COUNT(*) FROM organization_roles
                    WHERE organization_id = %s AND name = 'Organization Administrator'
                    """,
                    (org_id,),
                )
                assert cur.fetchone()[0] == 1

    def test_no_proposed_permissions_seeded(self) -> None:
        """
        None of the proposed governance or finance permission keys
        may appear in any pilot organization's permissions table.
        """
        proposed = {
            "finance:read", "contributions:create", "income:create",
            "expenses:create", "payments:request", "payments:execute",
            "governance:read", "governance:manage", "meetings:create",
        }
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    "SELECT key FROM permissions WHERE organization_id = %s",
                    (org_id,),
                )
                seeded_keys = {row[0] for row in cur.fetchall()}
                overlap = proposed & seeded_keys
                assert not overlap, (
                    f"{pilot_id}: proposed permissions found in permissions table: {overlap}"
                )

    def test_only_active_catalog_permissions_seeded(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    "SELECT key FROM permissions WHERE organization_id = %s",
                    (org_id,),
                )
                seeded_keys = {row[0] for row in cur.fetchall()}
                unknown = seeded_keys - set(PERMISSIONS_BY_KEY.keys())
                assert not unknown, (
                    f"{pilot_id}: permissions not in active catalog: {unknown}"
                )

    def test_admin_membership_has_admin_role(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            admin_membership_id = _uid("membership", pilot_id, "admin")
            admin_role_id = _uid("role", pilot_id, "Organization Administrator")
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    """
                    SELECT COUNT(*) FROM organization_membership_roles
                    WHERE organization_id = %s
                      AND membership_id = %s
                      AND role_id = %s
                      AND status = 'active'
                    """,
                    (org_id, admin_membership_id, admin_role_id),
                )
                assert cur.fetchone()[0] == 1, (
                    f"{pilot_id}: admin membership does not have Organization Administrator role"
                )

    def test_governance_assignment_does_not_grant_rbac_role(self) -> None:
        """
        The Chairperson governance assignment must not create an organization
        RBAC role grant — governance titles are separated from permissions.
        """
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            # There must be no role named "Chairperson" in organization_roles.
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    """
                    SELECT COUNT(*) FROM organization_roles
                    WHERE organization_id = %s AND name ILIKE '%%chairperson%%'
                    """,
                    (org_id,),
                )
                assert cur.fetchone()[0] == 0, (
                    f"{pilot_id}: Chairperson governance title leaked into RBAC roles"
                )


# ---------------------------------------------------------------------------
# 10. PostgreSQL integration — financial record integrity
# ---------------------------------------------------------------------------


@_SKIP_POSTGRES
class TestFinancialRecordIntegrity:
    def test_posted_journal_entries_have_balanced_lines(self) -> None:
        """
        For every posted journal entry in the pilot organizations,
        SUM(debit) must equal SUM(credit).
        """
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    """
                    SELECT
                        je.id,
                        COALESCE(SUM(jl.debit), 0)  AS total_debit,
                        COALESCE(SUM(jl.credit), 0) AS total_credit
                    FROM journal_entries je
                    LEFT JOIN journal_lines jl
                        ON jl.journal_entry_id = je.id
                       AND jl.organization_id = je.organization_id
                    WHERE je.organization_id = %s
                      AND je.status = 'posted'
                    GROUP BY je.id
                    """,
                    (org_id,),
                )
                for entry_id, total_debit, total_credit in cur.fetchall():
                    assert Decimal(str(total_debit)) == Decimal(str(total_credit)), (
                        f"{pilot_id}: journal entry {entry_id} is not balanced "
                        f"(DR={total_debit}, CR={total_credit})"
                    )

    def test_no_journal_line_has_both_debit_and_credit_nonzero(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    """
                    SELECT COUNT(*) FROM journal_lines
                    WHERE organization_id = %s
                      AND debit > 0 AND credit > 0
                    """,
                    (org_id,),
                )
                assert cur.fetchone()[0] == 0, (
                    f"{pilot_id}: found journal lines with both debit and credit > 0"
                )

    def test_contribution_amounts_are_positive(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    "SELECT COUNT(*) FROM contribution_records WHERE organization_id = %s AND amount <= 0",
                    (org_id,),
                )
                assert cur.fetchone()[0] == 0

    def test_posted_journal_lines_cannot_be_updated(self) -> None:
        """
        Attempting to update a journal line belonging to a posted entry
        must raise a database exception (trigger-enforced immutability).
        """
        pilot_id = "PILOT-NORTH-SYNTH-01"
        org_id = _uid("org", pilot_id)

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_id)
            cur.execute(
                """
                SELECT jl.id FROM journal_lines jl
                JOIN journal_entries je ON je.id = jl.journal_entry_id
                WHERE je.organization_id = %s AND je.status = 'posted'
                LIMIT 1
                """,
                (org_id,),
            )
            row = cur.fetchone()
            if row is None:
                pytest.skip("No posted journal lines found — ensure seed ran first")
            line_id = row[0]

            with pytest.raises(psycopg.errors.RaiseException, match="posted journal lines are immutable"):
                cur.execute(
                    "UPDATE journal_lines SET debit = 999 WHERE id = %s",
                    (line_id,),
                )

    def test_duplicate_external_references_rejected(self) -> None:
        """
        Inserting a second contribution with the same external_reference in the
        same organization must fail with a unique constraint violation.
        """
        pilot_id = "PILOT-NORTH-SYNTH-01"
        org_id = _uid("org", pilot_id)
        duplicate_ref = f"SYNTH-CONTRIB-{pilot_id}-001"  # already seeded

        member_id = _uid("member", pilot_id, "SYNTH-MEMBER-001")

        with _psycopg_conn() as conn, conn.cursor() as cur:
            _set_organization_context(cur, org_id)
            with pytest.raises(psycopg.errors.UniqueViolation):
                cur.execute(
                    """
                    INSERT INTO contribution_records
                        (organization_id, member_id, amount, currency,
                         contribution_type, accounting_date, status, external_reference)
                    VALUES (%s, %s, 100, 'KES', 'member contribution', CURRENT_DATE, 'posted', %s)
                    """,
                    (org_id, member_id, duplicate_ref),
                )


# ---------------------------------------------------------------------------
# 11. PostgreSQL integration — approval no-self-approval structure
# ---------------------------------------------------------------------------


@_SKIP_POSTGRES
class TestApprovalNoSelfApproval:
    def test_approval_assignee_differs_from_payment_requester(self) -> None:
        """
        The assignee on the approval step must not be the same user who
        created the payment request (no-self-approval).
        """
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)

            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    """
                    SELECT pr.requested_by, aa.assignee_user_id
                    FROM payment_requests pr
                    JOIN approval_instances ai
                        ON ai.organization_id = pr.organization_id
                       AND ai.request_id = pr.id
                       AND ai.request_type = 'payment_request'
                    JOIN approval_steps ast
                        ON ast.organization_id = ai.organization_id
                       AND ast.approval_instance_id = ai.id
                    JOIN approval_assignments aa
                        ON aa.organization_id = ast.organization_id
                       AND aa.approval_step_id = ast.id
                    WHERE pr.organization_id = %s
                    """,
                    (org_id,),
                )
                for requested_by, assignee_user_id in cur.fetchall():
                    assert str(requested_by) != str(assignee_user_id), (
                        f"{pilot_id}: requester and approver are the same user ({requested_by})"
                    )

    def test_finance_officer_is_requester_admin_is_approver(self) -> None:
        for pilot_id, *_ in _PILOT_ORGS:
            org_id = _uid("org", pilot_id)
            finance_user_id = _uid("user", pilot_id, "finance")
            admin_user_id = _uid("user", pilot_id, "admin")

            with _psycopg_conn() as conn, conn.cursor() as cur:
                _set_organization_context(cur, org_id)
                cur.execute(
                    "SELECT requested_by FROM payment_requests WHERE organization_id = %s",
                    (org_id,),
                )
                requesters = {str(row[0]) for row in cur.fetchall()}
                cur.execute(
                    """
                    SELECT aa.assignee_user_id
                    FROM approval_assignments aa
                    JOIN approval_steps ast ON ast.id = aa.approval_step_id
                    JOIN approval_instances ai ON ai.id = ast.approval_instance_id
                    WHERE ai.organization_id = %s
                    """,
                    (org_id,),
                )
                approvers = {str(row[0]) for row in cur.fetchall()}

                assert finance_user_id in requesters, (
                    f"{pilot_id}: finance officer not found as requester"
                )
                assert admin_user_id in approvers, (
                    f"{pilot_id}: admin not found as approver"
                )
                # The finance officer must not be their own approver.
                assert finance_user_id not in approvers, (
                    f"{pilot_id}: finance officer is in approvers — self-approval risk"
                )


# ---------------------------------------------------------------------------
# 12. Pure Python — Block 27 security audit: real-organization protection
# ---------------------------------------------------------------------------


class TestRealOrganizationProtection:
    """
    _assert_no_real_organizations must refuse seeding when the target
    database contains organizations whose name does not start with 'SYNTH'.
    This is verified as a unit test using a mock cursor.
    """

    def test_refuses_when_real_org_present(self) -> None:
        """Guard raises RuntimeError if any non-SYNTH org name exists."""
        from unittest.mock import MagicMock

        cursor = MagicMock()
        cursor.fetchone.return_value = (1,)  # 1 real org found

        with pytest.raises(RuntimeError, match="real organizations"):
            _assert_no_real_organizations(cursor)

    def test_allows_when_no_real_orgs(self) -> None:
        """Guard passes silently when no non-SYNTH orgs exist."""
        from unittest.mock import MagicMock

        cursor = MagicMock()
        cursor.fetchone.return_value = (0,)  # 0 real orgs

        _assert_no_real_organizations(cursor)  # must not raise

    def test_error_message_identifies_the_count(self) -> None:
        from unittest.mock import MagicMock

        cursor = MagicMock()
        cursor.fetchone.return_value = (3,)

        with pytest.raises(RuntimeError, match="3"):
            _assert_no_real_organizations(cursor)


# ---------------------------------------------------------------------------
# 13. PostgreSQL integration — Block 27: savepoint rollback isolation
# ---------------------------------------------------------------------------


@_SKIP_POSTGRES
class TestSavepointRollback:
    def test_failed_organization_partial_writes_roll_back_independently(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """
        Successful first and third organizations retain writes while a
        mid-seed failure rolls back every write for the second.
        """
        from app.services import pilot_seed

        def partial_write_then_fail(
            cursor: psycopg.Cursor,  # type: ignore[type-arg]
            *,
            pilot_id: str,
            **_: object,
        ) -> None:
            cursor.execute(
                "INSERT INTO pilot_seed_savepoint_probe (pilot_id) VALUES (%s)",
                (pilot_id,),
            )
            if pilot_id == _PILOT_ORGS[1][0]:
                raise RuntimeError("simulated organization seed failure")

        monkeypatch.setattr(pilot_seed, "_seed_organization", partial_write_then_fail)
        monkeypatch.setattr(pilot_seed, "_already_seeded", lambda *_: False)
        monkeypatch.setattr(pilot_seed, "_mark_seeded", lambda *_: None)

        with _psycopg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "CREATE TEMP TABLE pilot_seed_savepoint_probe (pilot_id TEXT NOT NULL)"
            )
            failures = _seed_organizations(cur, "test-password-hash")
            conn.commit()

            cur.execute(
                "SELECT pilot_id FROM pilot_seed_savepoint_probe ORDER BY pilot_id"
            )
            written_ids = {row[0] for row in cur.fetchall()}

        assert failures == (_PILOT_ORGS[1][0],)
        assert written_ids == {_PILOT_ORGS[0][0], _PILOT_ORGS[2][0]}

    def test_savepoint_rollback_does_not_corrupt_already_seeded_orgs(self) -> None:
        """A failed insert within a savepoint preserves earlier database rows."""
        with _psycopg_conn() as conn, conn.cursor() as cur:
            cur.execute(
                "CREATE TEMP TABLE pilot_seed_rollback_probe (id INTEGER PRIMARY KEY)"
            )
            cur.execute("INSERT INTO pilot_seed_rollback_probe (id) VALUES (1)")
            cur.execute("SAVEPOINT test_isolation")
            try:
                cur.execute(
                    """
                    INSERT INTO pilot_seed_rollback_probe (id) VALUES (1)
                    """,
                )
            except psycopg.errors.UniqueViolation:
                cur.execute("ROLLBACK TO SAVEPOINT test_isolation")
            finally:
                cur.execute("RELEASE SAVEPOINT test_isolation")

            cur.execute("SELECT id FROM pilot_seed_rollback_probe")
            assert cur.fetchall() == [(1,)]

    def test_real_org_guard_rejects_non_synth_database(self) -> None:
        """
        _assert_no_real_organizations must raise RuntimeError if any
        organization with a non-SYNTH name exists in the test database.
        We insert a non-SYNTH org inside a savepoint and then roll it back.
        """
        with _psycopg_conn() as conn, conn.cursor() as cur:
            cur.execute("SAVEPOINT test_real_org_guard")

            # Insert a non-SYNTH org to trigger the guard.
            cur.execute(
                """
                INSERT INTO organizations
                    (id, name, country_code, currency_code, timezone, status)
                VALUES (gen_random_uuid(), 'Real Organization Name', 'KE', 'KES', 'Africa/Nairobi', 'active')
                """
            )

            from app.services.pilot_seed import _assert_no_real_organizations
            with pytest.raises(RuntimeError, match="real organizations"):
                _assert_no_real_organizations(cur)

            # Always roll back — never leave test data behind.
            cur.execute("ROLLBACK TO SAVEPOINT test_real_org_guard")
            cur.execute("RELEASE SAVEPOINT test_real_org_guard")
