"""Add organization role authorization integrity and catalog seeds.

Revision ID: 4f21c87a6d90
Revises: 1010c6a381cc
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy import text

revision: str = "4f21c87a6d90"
down_revision: str | Sequence[str] | None = "1010c6a381cc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


PERMISSION_ROWS = (
    ("memberships:read", "membership", "View organization account membership records."),
    ("memberships:invite", "membership", "Create and revoke organization membership invitations."),
    ("memberships:update", "membership", "Change or revoke organization account membership status."),
    ("roles:read", "role_administration", "View organization roles, the permission catalog, and effective permissions."),
    ("roles:update", "role_administration", "Create or update custom roles and their permission grants."),
    ("roles:assign", "role_administration", "Assign or revoke organization roles and auditor access."),
    ("audit:read", "audit", "Read organization audit events only; this does not grant access to other organization data."),
)

SYSTEM_ROLE_ROWS = (
    ("Organization Administrator", "Operational organization administration."),
    ("Project Coordinator", "Role template; grants no permissions by itself."),
    ("Finance Officer", "Role template; grants no permissions by itself."),
    ("General Staff or Volunteer", "Role template; grants no permissions by itself."),
)

ADMIN_PERMISSION_KEYS = tuple(row[0] for row in PERMISSION_ROWS)


def upgrade() -> None:
    op.alter_column(
        "organization_invitations",
        "expires_at",
        type_=sa.DateTime(timezone=True),
        postgresql_using="expires_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "auditor_assignments",
        "starts_at",
        type_=sa.DateTime(timezone=True),
        postgresql_using="starts_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "auditor_assignments",
        "expires_at",
        type_=sa.DateTime(timezone=True),
        postgresql_using="expires_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "auditor_assignments",
        "revoked_at",
        type_=sa.DateTime(timezone=True),
        postgresql_using="revoked_at AT TIME ZONE 'UTC'",
    )
    op.add_column(
        "organization_roles",
        sa.Column(
            "role_type",
            sa.String(length=20),
            server_default="custom",
            nullable=False,
        ),
    )
    op.create_unique_constraint(
        "permissions_org_id_key", "permissions", ["organization_id", "id"]
    )
    op.create_unique_constraint(
        "permissions_org_key_key", "permissions", ["organization_id", "key"]
    )
    op.create_unique_constraint(
        "auditor_assignments_org_id_key",
        "auditor_assignments",
        ["organization_id", "id"],
    )
    op.create_foreign_key(
        "organization_role_permissions_org_role_fkey",
        "organization_role_permissions",
        "organization_roles",
        ["organization_id", "role_id"],
        ["organization_id", "id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "organization_role_permissions_org_permission_fkey",
        "organization_role_permissions",
        "permissions",
        ["organization_id", "permission_id"],
        ["organization_id", "id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "organization_membership_roles_org_membership_fkey",
        "organization_membership_roles",
        "organization_memberships",
        ["organization_id", "membership_id"],
        ["organization_id", "id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "organization_membership_roles_org_role_fkey",
        "organization_membership_roles",
        "organization_roles",
        ["organization_id", "role_id"],
        ["organization_id", "id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "role_assignment_history_org_membership_fkey",
        "role_assignment_history",
        "organization_memberships",
        ["organization_id", "membership_id"],
        ["organization_id", "id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "role_assignment_history_org_role_fkey",
        "role_assignment_history",
        "organization_roles",
        ["organization_id", "role_id"],
        ["organization_id", "id"],
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "auditor_access_history_org_assignment_fkey",
        "auditor_access_history",
        "auditor_assignments",
        ["organization_id", "auditor_assignment_id"],
        ["organization_id", "id"],
        ondelete="RESTRICT",
    )

    connection = op.get_bind()
    organizations = connection.execute(
        text("SELECT id FROM organizations ORDER BY id")
    ).scalars()
    for organization_id in organizations:
        connection.execute(
            text(
                "SELECT set_config('app.current_organization_id', :organization_id, true)"
            ),
            {"organization_id": str(organization_id)},
        )
        connection.execute(
            text(
                """
                INSERT INTO organization_roles
                    (organization_id, name, description, role_type, status)
                VALUES
                    (:organization_id, :name, :description, 'system', 'active')
                ON CONFLICT (organization_id, name)
                DO UPDATE SET
                    role_type = 'system',
                    description = COALESCE(
                        organization_roles.description,
                        EXCLUDED.description
                    )
                """
            ),
            [
                {
                    "organization_id": organization_id,
                    "name": name,
                    "description": description,
                }
                for name, description in SYSTEM_ROLE_ROWS
            ],
        )
        connection.execute(
            text(
                """
                INSERT INTO permissions
                    (organization_id, key, category, description, status)
                VALUES
                    (:organization_id, :key, :category, :description, 'active')
                ON CONFLICT (organization_id, key)
                DO UPDATE SET
                    category = EXCLUDED.category,
                    description = EXCLUDED.description,
                    status = 'active'
                """
            ),
            [
                {
                    "organization_id": organization_id,
                    "key": key,
                    "category": domain,
                    "description": description,
                }
                for key, domain, description in PERMISSION_ROWS
            ],
        )
        connection.execute(
            text(
                """
                INSERT INTO organization_role_permissions
                    (organization_id, role_id, permission_id)
                SELECT :organization_id, role.id, permission.id
                FROM organization_roles AS role
                JOIN permissions AS permission
                  ON permission.organization_id = role.organization_id
                WHERE role.organization_id = :organization_id
                  AND role.name = 'Organization Administrator'
                  AND permission.key = ANY(:permission_keys)
                ON CONFLICT (organization_id, role_id, permission_id) DO NOTHING
                """
            ),
            {
                "organization_id": organization_id,
                "permission_keys": list(ADMIN_PERMISSION_KEYS),
            },
        )

    connection.execute(
        text(
            """
            CREATE OR REPLACE FUNCTION openkundi_prevent_audit_mutation()
            RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'audit and authorization history is immutable'
                    USING ERRCODE = 'integrity_constraint_violation';
            END;
            $$;
            """
        )
    )
    for table_name in (
        "audit_events",
        "audit_event_changes",
        "role_assignment_history",
        "auditor_access_history",
    ):
        connection.execute(
            text(
                f"""
                CREATE TRIGGER openkundi_prevent_audit_mutation
                BEFORE UPDATE OR DELETE ON "{table_name}"
                FOR EACH ROW
                EXECUTE FUNCTION openkundi_prevent_audit_mutation()
                """
            )
        )


def downgrade() -> None:
    connection = op.get_bind()
    for table_name in (
        "auditor_access_history",
        "role_assignment_history",
        "audit_event_changes",
        "audit_events",
    ):
        connection.execute(
            text(
                f'DROP TRIGGER IF EXISTS openkundi_prevent_audit_mutation ON "{table_name}"'
            )
        )
    connection.execute(
        text("DROP FUNCTION IF EXISTS openkundi_prevent_audit_mutation()")
    )
    op.drop_constraint(
        "auditor_access_history_org_assignment_fkey",
        "auditor_access_history",
        type_="foreignkey",
    )
    op.drop_constraint(
        "role_assignment_history_org_role_fkey",
        "role_assignment_history",
        type_="foreignkey",
    )
    op.drop_constraint(
        "role_assignment_history_org_membership_fkey",
        "role_assignment_history",
        type_="foreignkey",
    )
    op.drop_constraint(
        "organization_membership_roles_org_role_fkey",
        "organization_membership_roles",
        type_="foreignkey",
    )
    op.drop_constraint(
        "organization_membership_roles_org_membership_fkey",
        "organization_membership_roles",
        type_="foreignkey",
    )
    op.drop_constraint(
        "organization_role_permissions_org_permission_fkey",
        "organization_role_permissions",
        type_="foreignkey",
    )
    op.drop_constraint(
        "organization_role_permissions_org_role_fkey",
        "organization_role_permissions",
        type_="foreignkey",
    )
    op.drop_constraint(
        "auditor_assignments_org_id_key",
        "auditor_assignments",
        type_="unique",
    )
    op.drop_constraint("permissions_org_key_key", "permissions", type_="unique")
    op.drop_constraint("permissions_org_id_key", "permissions", type_="unique")
    op.drop_column("organization_roles", "role_type")
    op.alter_column(
        "auditor_assignments",
        "revoked_at",
        type_=sa.DateTime(timezone=False),
        postgresql_using="revoked_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "auditor_assignments",
        "expires_at",
        type_=sa.DateTime(timezone=False),
        postgresql_using="expires_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "auditor_assignments",
        "starts_at",
        type_=sa.DateTime(timezone=False),
        postgresql_using="starts_at AT TIME ZONE 'UTC'",
    )
    op.alter_column(
        "organization_invitations",
        "expires_at",
        type_=sa.DateTime(timezone=False),
        postgresql_using="expires_at AT TIME ZONE 'UTC'",
    )
