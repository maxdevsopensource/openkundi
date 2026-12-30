"""Align governance model metadata and indexes.

Revision ID: 1b8f6c2d4a30
Revises: 7d2b4c8e6a91
"""

from collections.abc import Sequence

from alembic import op

revision: str = "1b8f6c2d4a30"
down_revision: str | Sequence[str] | None = "7d2b4c8e6a91"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_foreign_key(
        "governance_assignments_initiated_by_users_fkey",
        "governance_assignments",
        "users",
        ["initiated_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "governance_assignments_approved_by_users_fkey",
        "governance_assignments",
        "users",
        ["approved_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "meeting_action_items_verified_by_users_fkey",
        "meeting_action_items",
        "users",
        ["verified_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "meeting_minutes_submitted_by_users_fkey",
        "meeting_minutes",
        "users",
        ["submitted_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "meeting_minutes_approved_by_users_fkey",
        "meeting_minutes",
        "users",
        ["approved_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "meeting_resolutions_approved_by_users_fkey",
        "meeting_resolutions",
        "users",
        ["approved_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "meetings_organizer_user_id_users_fkey",
        "meetings",
        "users",
        ["organizer_user_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_index(
        "ix_governance_action_evidence_org_action",
        "governance_action_evidence",
        ["organization_id", "action_id"],
    )
    op.create_index(
        "ix_governance_appointment_requests_org_state",
        "governance_appointment_requests",
        ["organization_id", "state"],
    )
    op.create_index(
        "ix_governance_motions_org_meeting_status",
        "governance_motions",
        ["organization_id", "meeting_id", "status"],
    )
    op.create_index(
        "ix_governance_quorum_evaluations_org_meeting",
        "governance_quorum_evaluations",
        ["organization_id", "meeting_id"],
    )
    op.create_index(
        "ix_governance_vacancies_org_status",
        "governance_vacancies",
        ["organization_id", "status"],
    )
    op.create_index(
        "ix_governance_vote_sessions_org_status",
        "governance_vote_sessions",
        ["organization_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_governance_vote_sessions_org_status", "governance_vote_sessions")
    op.drop_index("ix_governance_vacancies_org_status", "governance_vacancies")
    op.drop_index("ix_governance_quorum_evaluations_org_meeting", "governance_quorum_evaluations")
    op.drop_index("ix_governance_motions_org_meeting_status", "governance_motions")
    op.drop_index("ix_governance_appointment_requests_org_state", "governance_appointment_requests")
    op.drop_index("ix_governance_action_evidence_org_action", "governance_action_evidence")

    op.drop_constraint("meetings_organizer_user_id_users_fkey", "meetings", type_="foreignkey")
    op.drop_constraint("meeting_resolutions_approved_by_users_fkey", "meeting_resolutions", type_="foreignkey")
    op.drop_constraint("meeting_minutes_approved_by_users_fkey", "meeting_minutes", type_="foreignkey")
    op.drop_constraint("meeting_minutes_submitted_by_users_fkey", "meeting_minutes", type_="foreignkey")
    op.drop_constraint("meeting_action_items_verified_by_users_fkey", "meeting_action_items", type_="foreignkey")
    op.drop_constraint("governance_assignments_approved_by_users_fkey", "governance_assignments", type_="foreignkey")
    op.drop_constraint("governance_assignments_initiated_by_users_fkey", "governance_assignments", type_="foreignkey")
