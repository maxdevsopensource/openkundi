"""
OpenKundi CBO Pilot Synthetic Data Seeder
==========================================

This module inserts deterministic synthetic data for the three documented
CBO pilot organizations into a development or test database.

SAFETY RULES
------------
- Refuses to run against a production environment.
- Requires OPENKUNDI_PILOT_SEED_ENABLED=1 to be set explicitly.
- Must never be called at application startup.
- Uses only active permissions from PERMISSIONS_BY_KEY.
- Does not activate proposed governance or finance permissions.
- All data uses SYNTH prefixes; no real personal or financial information.
- Every INSERT uses ON CONFLICT DO NOTHING for idempotency.
- Financial journal entries carry balanced debit/credit lines.
- Refuses to seed any database that contains non-synthetic organizations.
- Each organization is seeded inside a savepoint; failure rolls back only
  that org's work without affecting already-completed organizations.
- Connection timeout is enforced to prevent indefinite hangs.

USAGE
-----
Set environment variables and call run_seed() directly, e.g.:

    OPENKUNDI_PILOT_SEED_ENABLED=1 \\
    APP_ENVIRONMENT=development \\
    uv run python -m app.services.pilot_seed

Required environment variables:
    POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD

Do not pass a pre-built DSN containing a password. The seeder constructs
the connection internally and never logs connection credentials.
"""

from __future__ import annotations

import os
import sys
import uuid
from datetime import UTC, date, datetime

import psycopg
from psycopg.types.json import Jsonb

from app.modules.auth.security import hash_password
from app.modules.authorization.catalog import (
    ADMINISTRATOR_PERMISSION_KEYS,
    PERMISSIONS_BY_KEY,
    SYSTEM_ROLE_TEMPLATES,
)

# ---------------------------------------------------------------------------
# Sentinel / environment guard
# ---------------------------------------------------------------------------

_ALLOWED_ENVIRONMENTS = frozenset({"development", "test"})

# Synthetic pilot password — test environments only, never production.
_PILOT_PASSWORD_PLAIN = "Synth-Pilot-2026!"

# ---------------------------------------------------------------------------
# Pilot organization profiles
# ---------------------------------------------------------------------------

# Each entry:  (pilot_id, org_name, country, currency, tz, member_count, description)
_PILOT_ORGS: tuple[tuple[str, str, str, str, str, int, str], ...] = (
    (
        "PILOT-NORTH-SYNTH-01",
        "SYNTH Northern Welfare Association",
        "KE",
        "KES",
        "Africa/Nairobi",
        8,
        "Synthetic northern-region pilot organization — 8 members.",
    ),
    (
        "PILOT-COAST-SYNTH-02",
        "SYNTH Coast Community Trust",
        "KE",
        "KES",
        "Africa/Nairobi",
        25,
        "Synthetic coastal-region pilot organization — 25 members.",
    ),
    (
        "PILOT-URBAN-SYNTH-03",
        "SYNTH Urban Development Group",
        "KE",
        "KES",
        "Africa/Nairobi",
        60,
        "Synthetic urban pilot organization — 60 members.",
    ),
)

# Standard pilot user role suffixes per organization.
_PILOT_USER_ROLES = (
    ("admin", "Organization Administrator"),
    ("member", "General Staff or Volunteer"),
    ("finance", "Finance Officer"),
    ("governance", "General Staff or Volunteer"),
    ("auditor", "General Staff or Volunteer"),
)

# ---------------------------------------------------------------------------
# Environment guard
# ---------------------------------------------------------------------------


def _check_allowed() -> None:
    """Refuse to run if the environment is not explicitly development or test."""
    enabled = os.getenv("OPENKUNDI_PILOT_SEED_ENABLED", "").strip()
    if enabled != "1":
        raise RuntimeError(
            "Pilot seed refused: OPENKUNDI_PILOT_SEED_ENABLED is not set to '1'."
        )
    env = os.getenv("APP_ENVIRONMENT", "").strip().lower()
    if env not in _ALLOWED_ENVIRONMENTS:
        raise RuntimeError(
            f"Pilot seed refused: APP_ENVIRONMENT='{env}' is not an allowed "
            f"environment. Permitted: {sorted(_ALLOWED_ENVIRONMENTS)}."
        )


def _seed_organizations(
    cursor: psycopg.Cursor,  # type: ignore[type-arg]
    password_hash: str,
) -> tuple[str, ...]:
    """Seed organizations independently and return IDs that failed."""
    failed: list[str] = []
    for pilot_id, name, country, currency, tz, member_count, description in _PILOT_ORGS:
        if _already_seeded(cursor, pilot_id):
            print(f"[pilot_seed] {pilot_id} already seeded — skipping.")
            continue

        savepoint = f"seed_{pilot_id.replace('-', '_').lower()}"
        print(f"[pilot_seed] Seeding {pilot_id} ...")
        cursor.execute(f"SAVEPOINT {savepoint}")
        try:
            _seed_organization(
                cursor,
                pilot_id=pilot_id,
                org_name=name,
                country=country,
                currency=currency,
                tz=tz,
                member_count=member_count,
                description=description,
                password_hash=password_hash,
            )
            _mark_seeded(cursor, pilot_id)
        except Exception:  # noqa: BLE001
            # Every seed failure must roll back its organization savepoint.
            cursor.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
            cursor.execute(f"RELEASE SAVEPOINT {savepoint}")
            failed.append(pilot_id)
            print(
                f"[pilot_seed] {pilot_id} failed; its changes were rolled back.",
                file=sys.stderr,
            )
        else:
            cursor.execute(f"RELEASE SAVEPOINT {savepoint}")
            print(f"[pilot_seed] {pilot_id} seeded.")

    return tuple(failed)


# ---------------------------------------------------------------------------
# Real-organization protection guard
# ---------------------------------------------------------------------------


def _assert_no_real_organizations(cursor: psycopg.Cursor) -> None:  # type: ignore[type-arg]
    """
    Refuse to seed if the target database contains any organization whose
    name does not start with 'SYNTH'. This prevents accidental pollution of
    a real database that was pointed to by mistake.
    """
    cursor.execute(
        "SELECT COUNT(*) FROM organizations WHERE name NOT LIKE 'SYNTH%'"
    )
    row = cursor.fetchone()
    real_count: int = row[0] if row is not None else 0
    if real_count > 0:
        raise RuntimeError(
            f"Pilot seed refused: the target database contains {real_count} "
            "organization(s) whose name does not start with 'SYNTH'. "
            "Seeding synthetic data into a database with real organizations "
            "is not permitted. Point POSTGRES_* variables at an isolated "
            "test database before running the seeder."
        )


# ---------------------------------------------------------------------------
# Deterministic UUID helpers
# ---------------------------------------------------------------------------

_NS = uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")


def _uid(*parts: str) -> str:
    """Return a deterministic UUID string from one or more string parts."""
    return str(uuid.uuid5(_NS, ":".join(parts)))


# ---------------------------------------------------------------------------
# Idempotency marker table
# ---------------------------------------------------------------------------


def _ensure_marker_table(cursor: psycopg.Cursor) -> None:  # type: ignore[type-arg]
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS pilot_seed_markers (
            pilot_org_id TEXT PRIMARY KEY,
            seeded_at    TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )


def _already_seeded(cursor: psycopg.Cursor, pilot_org_id: str) -> bool:  # type: ignore[type-arg]
    cursor.execute(
        """
        SELECT 1
        FROM pilot_seed_markers
        WHERE pilot_org_id = %s
          AND EXISTS (
              SELECT 1 FROM organizations WHERE id = %s
          )
        """,
        (pilot_org_id, _uid("org", pilot_org_id)),
    )
    return cursor.fetchone() is not None


def _mark_seeded(cursor: psycopg.Cursor, pilot_org_id: str) -> None:  # type: ignore[type-arg]
    cursor.execute(
        "INSERT INTO pilot_seed_markers (pilot_org_id) VALUES (%s) ON CONFLICT DO NOTHING",
        (pilot_org_id,),
    )


# ---------------------------------------------------------------------------
# Account classification seed
# ---------------------------------------------------------------------------

_ACCOUNT_CLASSIFICATIONS = (
    ("1000", "Assets", "debit"),
    ("2000", "Liabilities", "credit"),
    ("3000", "Equity", "credit"),
    ("4000", "Income", "credit"),
    ("5000", "Expenses", "debit"),
)


def _seed_account_classifications(cursor: psycopg.Cursor) -> None:  # type: ignore[type-arg]
    for code, name, normal_balance in _ACCOUNT_CLASSIFICATIONS:
        cursor.execute(
            """
            INSERT INTO financial_account_classifications (id, code, name, normal_balance)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (code) DO NOTHING
            """,
            (_uid("classification", code), code, name, normal_balance),
        )


# ---------------------------------------------------------------------------
# Single-organization seeder
# ---------------------------------------------------------------------------


def _seed_organization(
    cursor: psycopg.Cursor,  # type: ignore[type-arg]
    pilot_id: str,
    org_name: str,
    country: str,
    currency: str,
    tz: str,
    member_count: int,
    description: str,
    password_hash: str,
) -> None:
    now = datetime.now(UTC)
    org_id = _uid("org", pilot_id)

    # ── Organization ────────────────────────────────────────────────────────
    cursor.execute(
        """
        INSERT INTO organizations (id, name, country_code, currency_code, timezone, status)
        VALUES (%s, %s, %s, %s, %s, 'active')
        ON CONFLICT (id) DO NOTHING
        """,
        (org_id, org_name, country, currency, tz),
    )
    cursor.execute(
        "SELECT set_config('app.current_organization_id', %s, true)",
        (org_id,),
    )

    # ── Users and memberships ────────────────────────────────────────────────
    # Admin user is created first so membership FK constraints on financial
    # records (recorded_by, verified_by, configured_by) are satisfied.
    admin_user_id = _uid("user", pilot_id, "admin")
    admin_email = f"pilot-admin-{pilot_id.lower()}@synth.openkundi.test"

    cursor.execute(
        """
        INSERT INTO users (id, email, normalized_email, full_name, status, is_active, password_hash)
        VALUES (%s, %s, %s, %s, 'active', true, %s)
        ON CONFLICT (id) DO NOTHING
        """,
        (admin_user_id, admin_email, admin_email, f"SYNTH Admin {pilot_id}", password_hash),
    )
    cursor.execute(
        """
        INSERT INTO organization_memberships (id, organization_id, user_id, status, joined_at)
        VALUES (%s, %s, %s, 'active', %s)
        ON CONFLICT (organization_id, user_id) DO NOTHING
        """,
        (_uid("membership", pilot_id, "admin"), org_id, admin_user_id, now),
    )
    admin_membership_id = _uid("membership", pilot_id, "admin")

    # Remaining pilot role users
    for role_suffix, _role_template in _PILOT_USER_ROLES[1:]:
        u_id = _uid("user", pilot_id, role_suffix)
        email = f"pilot-{role_suffix}-{pilot_id.lower()}@synth.openkundi.test"
        cursor.execute(
            """
            INSERT INTO users (id, email, normalized_email, full_name, status, is_active, password_hash)
            VALUES (%s, %s, %s, %s, 'active', true, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            (u_id, email, email, f"SYNTH {role_suffix.capitalize()} {pilot_id}", password_hash),
        )
        cursor.execute(
            """
            INSERT INTO organization_memberships (id, organization_id, user_id, status, joined_at)
            VALUES (%s, %s, %s, 'active', %s)
            ON CONFLICT (organization_id, user_id) DO NOTHING
            """,
            (_uid("membership", pilot_id, role_suffix), org_id, u_id, now),
        )

    # Synthetic general members (SYNTH-MEMBER-NNN)
    for i in range(1, member_count + 1):
        m_label = f"SYNTH-MEMBER-{i:03d}"
        u_id = _uid("user", pilot_id, m_label)
        email = f"synth-member-{i:03d}-{pilot_id.lower()}@synth.openkundi.test"
        cursor.execute(
            """
            INSERT INTO users (id, email, normalized_email, full_name, status, is_active, password_hash)
            VALUES (%s, %s, %s, %s, 'active', true, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            (u_id, email, email, m_label, password_hash),
        )
        cursor.execute(
            """
            INSERT INTO organization_memberships (id, organization_id, user_id, status, joined_at)
            VALUES (%s, %s, %s, 'active', %s)
            ON CONFLICT (organization_id, user_id) DO NOTHING
            """,
            (_uid("membership", pilot_id, m_label), org_id, u_id, now),
        )
        # CBO member record
        cursor.execute(
            """
            INSERT INTO members (id, organization_id, full_name, membership_number, status)
            VALUES (%s, %s, %s, %s, 'active')
            ON CONFLICT (organization_id, id) DO NOTHING
            """,
            (
                _uid("member", pilot_id, m_label),
                org_id,
                m_label,
                f"MBR-{pilot_id}-{i:03d}",
            ),
        )

    # ── Organization roles and permissions ───────────────────────────────────
    role_id_map: dict[str, str] = {}
    for role_name, role_desc in SYSTEM_ROLE_TEMPLATES:
        role_id = _uid("role", pilot_id, role_name)
        role_id_map[role_name] = role_id
        cursor.execute(
            """
            INSERT INTO organization_roles (id, organization_id, name, description, role_type, status)
            VALUES (%s, %s, %s, %s, 'system', 'active')
            ON CONFLICT (organization_id, name) DO NOTHING
            """,
            (role_id, org_id, role_name, role_desc),
        )

    # Seed only active permissions from the approved catalog.
    perm_id_map: dict[str, str] = {}
    for perm_key, perm_def in PERMISSIONS_BY_KEY.items():
        perm_id = _uid("permission", pilot_id, perm_key)
        perm_id_map[perm_key] = perm_id
        cursor.execute(
            """
            INSERT INTO permissions (id, organization_id, key, category, description, status)
            VALUES (%s, %s, %s, %s, %s, 'active')
            ON CONFLICT (organization_id, key) DO NOTHING
            """,
            (perm_id, org_id, perm_key, perm_def.domain, perm_def.description),
        )

    # Grant all active permissions to Organization Administrator role.
    admin_role_id = role_id_map["Organization Administrator"]
    for perm_key in ADMINISTRATOR_PERMISSION_KEYS:
        if perm_key not in perm_id_map:
            continue
        cursor.execute(
            """
            INSERT INTO organization_role_permissions
                (id, organization_id, role_id, permission_id)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (organization_id, role_id, permission_id) DO NOTHING
            """,
            (
                _uid("role_perm", pilot_id, "admin", perm_key),
                org_id,
                admin_role_id,
                perm_id_map[perm_key],
            ),
        )

    # Assign admin membership → Organization Administrator role.
    cursor.execute(
        """
        INSERT INTO organization_membership_roles
            (id, organization_id, membership_id, role_id, status)
        VALUES (%s, %s, %s, %s, 'active')
        ON CONFLICT (organization_id, membership_id, role_id) DO NOTHING
        """,
        (
            _uid("membership_role", pilot_id, "admin"),
            org_id,
            admin_membership_id,
            admin_role_id,
        ),
    )

    # Assign audit:read to auditor pilot user via General Staff role.
    if "audit:read" in perm_id_map:
        auditor_membership_id = _uid("membership", pilot_id, "auditor")
        auditor_role_id = role_id_map.get("General Staff or Volunteer", "")
        if auditor_role_id:
            cursor.execute(
                """
                INSERT INTO organization_membership_roles
                    (id, organization_id, membership_id, role_id, status)
                VALUES (%s, %s, %s, %s, 'active')
                ON CONFLICT (organization_id, membership_id, role_id) DO NOTHING
                """,
                (
                    _uid("membership_role", pilot_id, "auditor"),
                    org_id,
                    auditor_membership_id,
                    auditor_role_id,
                ),
            )

    # ── Finance settings ─────────────────────────────────────────────────────
    cursor.execute(
        """
        INSERT INTO finance_settings (id, organization_id, accounting_basis, configured_by)
        VALUES (%s, %s, 'cash', %s)
        ON CONFLICT (organization_id) DO NOTHING
        """,
        (_uid("finance_settings", pilot_id), org_id, admin_user_id),
    )

    # ── Chart of accounts ────────────────────────────────────────────────────
    cursor.execute(
        "SELECT code, id FROM financial_account_classifications WHERE code = ANY(%s)",
        (["1000", "2000", "3000", "4000", "5000"],),
    )
    classification_ids: dict[str, str] = {row[0]: str(row[1]) for row in cursor.fetchall()}

    _accounts = (
        ("1001", "SYNTH Cash Account", "1000"),
        ("1002", "SYNTH Bank Account", "1000"),
        ("2001", "SYNTH Accounts Payable", "2000"),
        ("3001", "SYNTH Retained Surplus", "3000"),
        ("4001", "SYNTH Member Contributions", "4000"),
        ("4002", "SYNTH Grant Income", "4000"),
        ("4003", "SYNTH General Income", "4000"),
        ("5001", "SYNTH Meeting Expenses", "5000"),
        ("5002", "SYNTH Administration Expenses", "5000"),
    )
    account_id_map: dict[str, str] = {}
    for code, name, cls_code in _accounts:
        cls_id = classification_ids.get(cls_code)
        if cls_id is None:
            continue
        acct_id = _uid("account", pilot_id, code)
        account_id_map[code] = acct_id
        cursor.execute(
            """
            INSERT INTO financial_accounts
                (id, organization_id, code, name, classification_id, currency, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'active')
            ON CONFLICT (organization_id, code) DO NOTHING
            """,
            (acct_id, org_id, code, name, cls_id, currency),
        )

    # ── Financial period ─────────────────────────────────────────────────────
    period_id = _uid("period", pilot_id, "2026-Q4")
    cursor.execute(
        """
        INSERT INTO financial_periods
            (id, organization_id, name, period_start, period_end, status)
        VALUES (%s, %s, %s, %s, %s, 'open')
        ON CONFLICT (organization_id, period_start, period_end) DO NOTHING
        """,
        (period_id, org_id, "SYNTH 2026 Q4", date(2026, 10, 1), date(2026, 12, 31)),
    )

    # ── Approval policy ──────────────────────────────────────────────────────
    policy_id = _uid("approval_policy", pilot_id)
    cursor.execute(
        """
        INSERT INTO approval_policies (id, organization_id, name, status)
        VALUES (%s, %s, %s, 'active')
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (policy_id, org_id, "SYNTH Standard Approval Policy"),
    )
    finance_user_id = _uid("user", pilot_id, "finance")
    policy_version_id = _uid("approval_policy_version", pilot_id, "1")
    cursor.execute(
        """
        INSERT INTO approval_policy_versions
            (id, organization_id, policy_id, version, rules, status)
        VALUES (%s, %s, %s, 1, %s, 'active')
        ON CONFLICT (policy_id, version) DO NOTHING
        """,
        (
            policy_version_id,
            org_id,
            policy_id,
            Jsonb({
                "stages": [
                    {
                        "sequence": 1,
                        "type": "sequential",
                        "approvers": [str(finance_user_id)],
                        "required": 1,
                    }
                ]
            }),
        ),
    )

    # ── Contribution records with balanced journal entries ───────────────────
    for i in range(1, 4):
        m_label = f"SYNTH-MEMBER-{i:03d}"
        member_id = _uid("member", pilot_id, m_label)
        contrib_id = _uid("contribution", pilot_id, m_label)
        ext_ref = f"SYNTH-CONTRIB-{pilot_id}-{i:03d}"

        cursor.execute(
            """
            INSERT INTO contribution_records
                (id, organization_id, member_id, amount, currency,
                 contribution_type, accounting_date, status,
                 description, recorded_by, verified_by, external_reference)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'posted', %s, %s, %s, %s)
            ON CONFLICT (organization_id, id) DO NOTHING
            """,
            (
                contrib_id,
                org_id,
                member_id,
                "500.0000",
                currency,
                "member contribution",
                date(2026, 10, 15),
                f"Synthetic monthly contribution — {m_label}",
                admin_user_id,
                admin_user_id,
                ext_ref,
            ),
        )

        # Balanced journal entry: DR Cash / CR Member Contributions
        entry_id = _uid("journal_entry", pilot_id, "contrib", m_label)
        cursor.execute(
            """
            INSERT INTO journal_entries
                (id, organization_id, period_id, accounting_date, description, status, posted_at)
            VALUES (%s, %s, %s, %s, %s, 'posted', %s)
            ON CONFLICT (organization_id, id) DO NOTHING
            """,
            (
                entry_id,
                org_id,
                period_id,
                date(2026, 10, 15),
                f"SYNTH contribution — {m_label}",
                now,
            ),
        )
        cash_account_id = account_id_map.get("1001")
        income_account_id = account_id_map.get("4001")
        if cash_account_id and income_account_id:
            cursor.execute(
                """
                INSERT INTO journal_lines
                    (id, organization_id, journal_entry_id, account_id, debit, credit)
                VALUES (%s, %s, %s, %s, 500, 0)
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    _uid("jl_dr", pilot_id, "contrib", m_label),
                    org_id,
                    entry_id,
                    cash_account_id,
                ),
            )
            cursor.execute(
                """
                INSERT INTO journal_lines
                    (id, organization_id, journal_entry_id, account_id, debit, credit)
                VALUES (%s, %s, %s, %s, 0, 500)
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    _uid("jl_cr", pilot_id, "contrib", m_label),
                    org_id,
                    entry_id,
                    income_account_id,
                ),
            )

    # ── Income record ────────────────────────────────────────────────────────
    income_id = _uid("income", pilot_id, "grant-2026")
    income_ext_ref = f"SYNTH-INCOME-GRANT-{pilot_id}"
    cursor.execute(
        """
        INSERT INTO income_records
            (id, organization_id, amount, currency, source_type,
             accounting_date, description, status, external_reference,
             recorded_by, verified_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'recorded', %s, %s, %s)
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (
            income_id,
            org_id,
            "10000.0000",
            currency,
            "grant",
            date(2026, 11, 1),
            "SYNTH grant income — pilot scenario",
            income_ext_ref,
            admin_user_id,
            admin_user_id,
        ),
    )

    # ── Expense record ───────────────────────────────────────────────────────
    expense_id = _uid("expense", pilot_id, "meeting-2026-10")
    expense_ext_ref = f"SYNTH-EXPENSE-MTG-{pilot_id}"
    cursor.execute(
        """
        INSERT INTO expense_records
            (id, organization_id, amount, currency, expense_type,
             accounting_date, description, status, external_reference,
             recorded_by, verified_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'draft', %s, %s, %s)
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (
            expense_id,
            org_id,
            "2500.0000",
            currency,
            "meeting",
            date(2026, 10, 20),
            "SYNTH meeting venue and refreshments — pilot scenario",
            expense_ext_ref,
            admin_user_id,
            None,
        ),
    )

    # ── Payment request (finance officer requests, admin approves) ───────────
    payment_request_id = _uid("payment_request", pilot_id, "pr-001")
    cursor.execute(
        """
        INSERT INTO payment_requests
            (id, organization_id, amount, currency, purpose,
             request_date, requested_by, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending')
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (
            payment_request_id,
            org_id,
            "1200.0000",
            currency,
            "SYNTH venue booking for Q4 annual meeting — pilot scenario",
            date(2026, 11, 10),
            finance_user_id,
        ),
    )
    cursor.execute(
        """
        INSERT INTO payment_request_lines
            (id, organization_id, payment_request_id, description, amount)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (id) DO NOTHING
        """,
        (
            _uid("pr_line", pilot_id, "pr-001", "1"),
            org_id,
            payment_request_id,
            "SYNTH venue rental",
            "1200.0000",
        ),
    )

    # ── Approval chain: instance → step → assignment (admin approves, not finance) ──
    approval_instance_id = _uid("approval_instance", pilot_id, "pr-001")
    cursor.execute(
        """
        INSERT INTO approval_instances
            (id, organization_id, policy_version_id, request_type, request_id, status)
        VALUES (%s, %s, %s, 'payment_request', %s, 'pending')
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (approval_instance_id, org_id, policy_version_id, payment_request_id),
    )
    approval_step_id = _uid("approval_step", pilot_id, "pr-001", "1")
    cursor.execute(
        """
        INSERT INTO approval_steps
            (id, organization_id, approval_instance_id, sequence, stage_type, status)
        VALUES (%s, %s, %s, 1, 'sequential', 'pending')
        ON CONFLICT (organization_id, approval_instance_id, sequence) DO NOTHING
        """,
        (approval_step_id, org_id, approval_instance_id),
    )
    # Admin is the approver — explicitly not the finance officer who requested.
    cursor.execute(
        """
        INSERT INTO approval_assignments
            (id, organization_id, approval_step_id, assignee_user_id, status)
        VALUES (%s, %s, %s, %s, 'pending')
        ON CONFLICT (organization_id, approval_step_id, assignee_user_id) DO NOTHING
        """,
        (
            _uid("approval_assignment", pilot_id, "pr-001"),
            org_id,
            approval_step_id,
            admin_user_id,
        ),
    )

    # ── Governance structure ─────────────────────────────────────────────────
    structure_id = _uid("gov_structure", pilot_id)
    cursor.execute(
        """
        INSERT INTO governance_structures
            (id, organization_id, name, description, status)
        VALUES (%s, %s, %s, %s, 'active')
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (
            structure_id,
            org_id,
            "SYNTH Executive Committee",
            f"Synthetic governance structure for {pilot_id}",
        ),
    )
    body_id = _uid("gov_body", pilot_id, "exec")
    cursor.execute(
        """
        INSERT INTO governance_bodies
            (id, organization_id, structure_id, name, body_type, status)
        VALUES (%s, %s, %s, %s, 'committee', 'active')
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (body_id, org_id, structure_id, "SYNTH Executive Committee Body"),
    )

    for pos_name in ("Chairperson", "Secretary", "Treasurer"):
        pos_id = _uid("gov_position", pilot_id, pos_name)
        cursor.execute(
            """
            INSERT INTO governance_positions
                (id, organization_id, structure_id, name, position_type, status)
            VALUES (%s, %s, %s, %s, 'position', 'active')
            ON CONFLICT (organization_id, id) DO NOTHING
            """,
            (pos_id, org_id, structure_id, f"SYNTH {pos_name}"),
        )

    # Governance assignment — does NOT create an RBAC role grant.
    chair_pos_id = _uid("gov_position", pilot_id, "Chairperson")
    chair_member_id = _uid("member", pilot_id, "SYNTH-MEMBER-001")
    cursor.execute(
        """
        INSERT INTO governance_assignments
            (id, organization_id, position_id, membership_id, member_id,
             status, started_at, assignment_type, state, initiated_by, approved_by)
        VALUES (%s, %s, %s, %s, %s, 'active', %s, 'appointed', 'active', %s, %s)
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (
            _uid("gov_assignment", pilot_id, "Chairperson"),
            org_id,
            chair_pos_id,
            admin_membership_id,
            chair_member_id,
            now,
            admin_user_id,
            admin_user_id,
        ),
    )

    # ── Quorum rule ──────────────────────────────────────────────────────────
    quorum_id = _uid("quorum_rule", pilot_id)
    cursor.execute(
        """
        INSERT INTO governance_quorum_rules
            (id, organization_id, name, meeting_type, eligibility_source,
             minimum_percentage, proxies_count, apologies_count, quorum_loss_action, status, rules)
        VALUES (%s, %s, %s, 'general', 'active_members', 51.0, false, false, 'suspend', 'active', %s)
        ON CONFLICT (organization_id, name) DO NOTHING
        """,
        (
            quorum_id,
            org_id,
            "SYNTH Simple Majority Quorum",
            Jsonb({}),
        ),
    )

    # ── Meeting with agenda, attendance, resolution and action item ──────────
    meeting_id = _uid("meeting", pilot_id, "2026-11-agm")
    meeting_time = datetime(2026, 11, 15, 10, 0, 0, tzinfo=UTC)
    cursor.execute(
        """
        INSERT INTO meetings
            (id, organization_id, title, starts_at, body_id, meeting_type, purpose,
             timezone, location, meeting_method, organizer_user_id, status)
        VALUES (%s, %s, %s, %s, %s, 'general', %s, %s, %s, 'in_person', %s, 'completed')
        ON CONFLICT (organization_id, id) DO NOTHING
        """,
        (
            meeting_id,
            org_id,
            "SYNTH Annual General Meeting 2026",
            meeting_time,
            body_id,
            "SYNTH annual review and accounts presentation — pilot scenario",
            tz,
            "SYNTH Community Hall, Test Location",
            admin_user_id,
        ),
    )

    for pos, agenda_title in enumerate(
        (
            "SYNTH Opening and quorum confirmation",
            "SYNTH Financial report presentation",
            "SYNTH Election of officers",
            "SYNTH Any other business",
        ),
        start=1,
    ):
        cursor.execute(
            """
            INSERT INTO meeting_agenda_items
                (id, organization_id, meeting_id, position, title, status)
            VALUES (%s, %s, %s, %s, %s, 'completed')
            ON CONFLICT (id) DO NOTHING
            """,
            (
                _uid("agenda", pilot_id, str(pos)),
                org_id,
                meeting_id,
                pos,
                agenda_title,
            ),
        )

    for i in range(1, 4):
        m_label = f"SYNTH-MEMBER-{i:03d}"
        u_id = _uid("user", pilot_id, m_label)
        participant_id = _uid("meeting_participant", pilot_id, m_label)
        cursor.execute(
            """
            INSERT INTO meeting_participants
                (id, organization_id, meeting_id, member_id, user_id, status)
            VALUES (%s, %s, %s, %s, %s, 'confirmed')
            ON CONFLICT (id) DO NOTHING
            """,
            (
                participant_id,
                org_id,
                meeting_id,
                _uid("member", pilot_id, m_label),
                u_id,
            ),
        )
        cursor.execute(
            """
            INSERT INTO meeting_attendance
                (id, organization_id, meeting_id, participant_id, attended, attendance_state, recorded_at)
            VALUES (%s, %s, %s, %s, true, 'present', %s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                _uid("attendance", pilot_id, m_label),
                org_id,
                meeting_id,
                participant_id,
                now,
            ),
        )

    resolution_id = _uid("resolution", pilot_id, "2026-agm-01")
    cursor.execute(
        """
        INSERT INTO meeting_resolutions
            (id, organization_id, meeting_id, title, content, status, resolution_number)
        VALUES (%s, %s, %s, %s, %s, 'recorded', %s)
        ON CONFLICT (id) DO NOTHING
        """,
        (
            resolution_id,
            org_id,
            meeting_id,
            "SYNTH Approval of financial accounts",
            "The meeting resolved to accept the synthetic financial accounts as presented.",
            f"SYNTH-RES-{pilot_id}-001",
        ),
    )

    cursor.execute(
        """
        INSERT INTO meeting_action_items
            (id, organization_id, meeting_id, resolution_id, title,
             assignee_user_id, due_date, status, evidence_requirement)
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'open', 'none')
        ON CONFLICT (id) DO NOTHING
        """,
        (
            _uid("action_item", pilot_id, "2026-agm-01"),
            org_id,
            meeting_id,
            resolution_id,
            "SYNTH Circulate approved accounts to members",
            admin_user_id,
            date(2026, 12, 15),
        ),
    )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def run_seed(
    *,
    host: str | None = None,
    port: int | None = None,
    dbname: str | None = None,
    user: str | None = None,
    password: str | None = None,
) -> None:
    """
    Seed all three pilot organizations into the target database.

    Connection parameters are optional overrides; if omitted the standard
    POSTGRES_* environment variables are used. No pre-built DSN is accepted
    because a password-containing string must never be logged.

    This function must only be called from explicit operator invocation.
    It must never be imported or called at application startup.
    """
    _check_allowed()

    # Resolve connection parameters from explicit args or environment.
    _host = host or os.getenv("POSTGRES_HOST", "127.0.0.1")
    _port = port or int(os.getenv("POSTGRES_PORT", "5432"))
    _dbname = dbname or os.getenv("POSTGRES_DB", "")
    _user = user or os.getenv("POSTGRES_USER", "")
    _password = password or os.getenv("POSTGRES_PASSWORD", "")

    print("[pilot_seed] Connecting to the configured PostgreSQL database.")

    password_hash = hash_password(_PILOT_PASSWORD_PLAIN)
    failed_organizations: tuple[str, ...] = ()

    with psycopg.connect(
        host=_host,
        port=_port,
        dbname=_dbname,
        user=_user,
        password=_password,
        connect_timeout=10,
    ) as conn, conn.cursor() as cur:
        _ensure_marker_table(cur)
        _assert_no_real_organizations(cur)
        _seed_account_classifications(cur)
        failed_organizations = _seed_organizations(cur, password_hash)
        conn.commit()

    if failed_organizations:
        failed_ids = ", ".join(failed_organizations)
        raise RuntimeError(
            f"Pilot seed completed with organization failures: {failed_ids}. "
            "Successful organizations were committed; failed organizations "
            "can be retried after resolving the reported database issue."
        )

    print("[pilot_seed] All pilot organizations seeded successfully.")


if __name__ == "__main__":
    try:
        run_seed()
    except RuntimeError as exc:
        label = "REFUSED" if str(exc).startswith("Pilot seed refused:") else "ERROR"
        print(f"[pilot_seed] {label}: {exc}", file=sys.stderr)
        sys.exit(1)
    except (psycopg.Error, OSError, ValueError) as exc:
        print(f"[pilot_seed] ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
