"""Add CBO governance backend entities.

Revision ID: 7d2b4c8e6a91
Revises: 7b3a9d1c4e62
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy import text
from sqlalchemy.dialects import postgresql

revision: str = "7d2b4c8e6a91"
down_revision: str | Sequence[str] | None = "7b3a9d1c4e62"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


TENANT_TABLES = (
    "governance_vacancies",
    "governance_appointment_requests",
    "governance_quorum_rules",
    "governance_motions",
    "governance_motion_amendments",
    "governance_quorum_evaluations",
    "governance_vote_sessions",
    "governance_eligible_voters",
    "governance_ballots",
    "governance_vote_results",
    "governance_action_evidence",
)


def _enable_tenant_rls(table_name: str) -> None:
    bind = op.get_bind()
    bind.execute(text(f'ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY'))
    bind.execute(text(f'ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY'))
    bind.execute(
        text(
            f"""
            CREATE POLICY openkundi_tenant_{table_name}
            ON "{table_name}"
            USING (
                organization_id = NULLIF(
                    current_setting('app.current_organization_id', true),
                    ''
                )::uuid
            )
            WITH CHECK (
                organization_id = NULLIF(
                    current_setting('app.current_organization_id', true),
                    ''
                )::uuid
            )
            """
        )
    )


def _common_columns() -> list:
    return [
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    ]


def upgrade() -> None:
    op.add_column("governance_structures", sa.Column("constitution_reference_id", sa.UUID(), nullable=True))
    op.add_column("governance_bodies", sa.Column("body_type", sa.String(length=32), server_default="committee", nullable=False))
    op.add_column("governance_positions", sa.Column("position_type", sa.String(length=32), server_default="position", nullable=False))
    op.add_column("governance_terms", sa.Column("term_number", sa.Integer(), server_default="1", nullable=False))
    op.add_column("governance_terms", sa.Column("source_decision_id", sa.UUID(), nullable=True))
    op.add_column("governance_assignments", sa.Column("assignment_type", sa.String(length=32), server_default="appointed", nullable=False))
    op.add_column("governance_assignments", sa.Column("state", sa.String(length=32), server_default="active", nullable=False))
    op.add_column("governance_assignments", sa.Column("reason", sa.Text(), nullable=True))
    op.add_column("governance_assignments", sa.Column("source_decision_id", sa.UUID(), nullable=True))
    op.add_column("governance_assignments", sa.Column("initiated_by", sa.UUID(), nullable=True))
    op.add_column("governance_assignments", sa.Column("approved_by", sa.UUID(), nullable=True))
    op.add_column("governance_assignments", sa.Column("acting_expires_at", sa.DateTime(timezone=True), nullable=True))

    op.add_column("meetings", sa.Column("body_id", sa.UUID(), nullable=True))
    op.add_column("meetings", sa.Column("meeting_type", sa.String(length=32), server_default="general", nullable=False))
    op.add_column("meetings", sa.Column("purpose", sa.Text(), nullable=True))
    op.add_column("meetings", sa.Column("timezone", sa.String(length=100), server_default="Africa/Nairobi", nullable=False))
    op.add_column("meetings", sa.Column("location", sa.String(length=500), nullable=True))
    op.add_column("meetings", sa.Column("meeting_method", sa.String(length=32), server_default="in_person", nullable=False))
    op.add_column("meetings", sa.Column("organizer_user_id", sa.UUID(), nullable=True))
    op.add_column("meeting_agenda_items", sa.Column("status", sa.String(length=32), server_default="draft", nullable=False))
    op.add_column("meeting_agenda_items", sa.Column("presenter_name", sa.String(length=200), nullable=True))
    op.add_column("meeting_participants", sa.Column("apology_text", sa.Text(), nullable=True))
    op.add_column("meeting_participants", sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("meeting_attendance", sa.Column("attendance_state", sa.String(length=32), server_default="absent", nullable=False))
    op.add_column("meeting_attendance", sa.Column("proxy_id", sa.UUID(), nullable=True))
    op.add_column("meeting_minutes", sa.Column("revision_id", sa.UUID(), nullable=True))
    op.add_column("meeting_minutes", sa.Column("submitted_by", sa.UUID(), nullable=True))
    op.add_column("meeting_minutes", sa.Column("approved_by", sa.UUID(), nullable=True))
    op.add_column("meeting_minutes", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("meeting_minutes", sa.Column("supersedes_id", sa.UUID(), nullable=True))
    op.add_column("meeting_resolutions", sa.Column("motion_id", sa.UUID(), nullable=True))
    op.add_column("meeting_resolutions", sa.Column("vote_result_id", sa.UUID(), nullable=True))
    op.add_column("meeting_resolutions", sa.Column("quorum_evaluation_id", sa.UUID(), nullable=True))
    op.add_column("meeting_resolutions", sa.Column("resolution_number", sa.String(length=100), nullable=True))
    op.add_column("meeting_resolutions", sa.Column("approved_by", sa.UUID(), nullable=True))
    op.add_column("meeting_resolutions", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("meeting_resolutions", sa.Column("supersedes_id", sa.UUID(), nullable=True))
    op.add_column("meeting_action_items", sa.Column("assignee_member_id", sa.UUID(), nullable=True))
    op.add_column("meeting_action_items", sa.Column("evidence_requirement", sa.String(length=32), server_default="none", nullable=False))
    op.add_column("meeting_action_items", sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("meeting_action_items", sa.Column("verified_by", sa.UUID(), nullable=True))

    op.create_table(
        "governance_vacancies",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("position_id", sa.UUID(), nullable=False),
        sa.Column("predecessor_assignment_id", sa.UUID(), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="open", nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("filled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_vacancies_org_id_key"),
    )

    op.create_table(
        "governance_appointment_requests",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("position_id", sa.UUID(), nullable=False),
        sa.Column("term_id", sa.UUID(), nullable=True),
        sa.Column("member_id", sa.UUID(), nullable=True),
        sa.Column("membership_id", sa.UUID(), nullable=True),
        sa.Column("assignment_type", sa.String(length=32), server_default="appointed", nullable=False),
        sa.Column("state", sa.String(length=32), server_default="draft", nullable=False),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_decision_id", sa.UUID(), nullable=True),
        sa.Column("initiated_by", sa.UUID(), nullable=False),
        sa.Column("approved_by", sa.UUID(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["initiated_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["approved_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_appointment_requests_org_id_key"),
    )

    op.create_table(
        "governance_quorum_rules",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("meeting_type", sa.String(length=32), server_default="general", nullable=False),
        sa.Column("eligibility_source", sa.String(length=32), server_default="active_members", nullable=False),
        sa.Column("minimum_count", sa.Integer(), nullable=True),
        sa.Column("minimum_percentage", sa.Float(), nullable=True),
        sa.Column("proxies_count", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("apologies_count", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("quorum_loss_action", sa.String(length=32), server_default="suspend", nullable=False),
        sa.Column("status", sa.String(length=32), server_default="active", nullable=False),
        sa.Column("rules", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_quorum_rules_org_id_key"),
        sa.UniqueConstraint("organization_id", "name", name="governance_quorum_rules_org_name_key"),
    )

    op.create_table(
        "governance_motions",
        *_common_columns(),
        sa.Column("meeting_id", sa.UUID(), nullable=False),
        sa.Column("agenda_item_id", sa.UUID(), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("exact_text", sa.Text(), nullable=False),
        sa.Column("proposer_id", sa.UUID(), nullable=False),
        sa.Column("seconder_id", sa.UUID(), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="draft", nullable=False),
        sa.Column("withdrawn_reason", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["proposer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["seconder_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_motions_org_id_key"),
    )

    op.create_table(
        "governance_motion_amendments",
        *_common_columns(),
        sa.Column("motion_id", sa.UUID(), nullable=False),
        sa.Column("exact_text", sa.Text(), nullable=False),
        sa.Column("proposed_by", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="proposed", nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["proposed_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_motion_amendments_org_id_key"),
    )

    op.create_table(
        "governance_quorum_evaluations",
        *_common_columns(),
        sa.Column("meeting_id", sa.UUID(), nullable=False),
        sa.Column("rule_id", sa.UUID(), nullable=False),
        sa.Column("rule_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("eligible_count", sa.Integer(), nullable=False),
        sa.Column("qualifying_count", sa.Integer(), nullable=False),
        sa.Column("proxy_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("result", sa.String(length=32), nullable=False),
        sa.Column("evaluated_by", sa.UUID(), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evaluated_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_quorum_evaluations_org_id_key"),
    )

    op.create_table(
        "governance_vote_sessions",
        *_common_columns(),
        sa.Column("motion_id", sa.UUID(), nullable=False),
        sa.Column("quorum_evaluation_id", sa.UUID(), nullable=False),
        sa.Column("rule_id", sa.UUID(), nullable=True),
        sa.Column("rule_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("voting_method", sa.String(length=32), server_default="open", nullable=False),
        sa.Column("secrecy_mode", sa.String(length=32), server_default="open", nullable=False),
        sa.Column("majority_type", sa.String(length=32), server_default="simple", nullable=False),
        sa.Column("eligible_voter_count", sa.Integer(), nullable=False),
        sa.Column("opens_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closes_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="configured", nullable=False),
        sa.Column("opened_by", sa.UUID(), nullable=True),
        sa.Column("closed_by", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["opened_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["closed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_vote_sessions_org_id_key"),
        sa.UniqueConstraint("organization_id", "motion_id", name="governance_vote_sessions_org_motion_key"),
    )

    op.create_table(
        "governance_eligible_voters",
        *_common_columns(),
        sa.Column("vote_session_id", sa.UUID(), nullable=False),
        sa.Column("member_id", sa.UUID(), nullable=True),
        sa.Column("user_id", sa.UUID(), nullable=True),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_eligible_voters_org_id_key"),
        sa.UniqueConstraint("organization_id", "vote_session_id", "user_id", name="governance_eligible_voters_org_session_user_key"),
    )

    op.create_table(
        "governance_ballots",
        *_common_columns(),
        sa.Column("vote_session_id", sa.UUID(), nullable=False),
        sa.Column("eligible_voter_id", sa.UUID(), nullable=False),
        sa.Column("choice", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="valid", nullable=False),
        sa.Column("cast_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("correction_count", sa.Integer(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_ballots_org_id_key"),
        sa.UniqueConstraint("organization_id", "vote_session_id", "eligible_voter_id", name="governance_ballots_org_session_voter_key"),
    )

    op.create_table(
        "governance_vote_results",
        *_common_columns(),
        sa.Column("vote_session_id", sa.UUID(), nullable=False),
        sa.Column("for_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("against_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("abstain_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("invalid_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("eligible_count", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(length=32), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_vote_results_org_id_key"),
        sa.UniqueConstraint("organization_id", "vote_session_id", name="governance_vote_results_org_session_key"),
    )

    op.create_table(
        "governance_action_evidence",
        *_common_columns(),
        sa.Column("action_id", sa.UUID(), nullable=False),
        sa.Column("evidence_type", sa.String(length=32), server_default="text", nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("submitted_by", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="submitted", nullable=False),
        sa.Column("reviewed_by", sa.UUID(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["submitted_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="governance_action_evidence_org_id_key"),
    )

    for table_name in TENANT_TABLES:
        _enable_tenant_rls(table_name)


def downgrade() -> None:
    for table_name in reversed(TENANT_TABLES):
        op.execute(text(f'DROP POLICY IF EXISTS openkundi_tenant_{table_name} ON "{table_name}"'))
        op.execute(text(f'ALTER TABLE "{table_name}" NO FORCE ROW LEVEL SECURITY'))
        op.execute(text(f'ALTER TABLE "{table_name}" DISABLE ROW LEVEL SECURITY'))
    for table_name in reversed(TENANT_TABLES):
        op.drop_table(table_name)

    op.drop_column("meeting_action_items", "verified_by")
    op.drop_column("meeting_action_items", "completed_at")
    op.drop_column("meeting_action_items", "evidence_requirement")
    op.drop_column("meeting_action_items", "assignee_member_id")
    op.drop_column("meeting_resolutions", "supersedes_id")
    op.drop_column("meeting_resolutions", "approved_at")
    op.drop_column("meeting_resolutions", "approved_by")
    op.drop_column("meeting_resolutions", "resolution_number")
    op.drop_column("meeting_resolutions", "quorum_evaluation_id")
    op.drop_column("meeting_resolutions", "vote_result_id")
    op.drop_column("meeting_resolutions", "motion_id")
    op.drop_column("meeting_minutes", "supersedes_id")
    op.drop_column("meeting_minutes", "approved_at")
    op.drop_column("meeting_minutes", "approved_by")
    op.drop_column("meeting_minutes", "submitted_by")
    op.drop_column("meeting_minutes", "revision_id")
    op.drop_column("meeting_attendance", "proxy_id")
    op.drop_column("meeting_attendance", "attendance_state")
    op.drop_column("meeting_participants", "responded_at")
    op.drop_column("meeting_participants", "apology_text")
    op.drop_column("meeting_agenda_items", "presenter_name")
    op.drop_column("meeting_agenda_items", "status")
    op.drop_column("meetings", "organizer_user_id")
    op.drop_column("meetings", "meeting_method")
    op.drop_column("meetings", "location")
    op.drop_column("meetings", "timezone")
    op.drop_column("meetings", "purpose")
    op.drop_column("meetings", "meeting_type")
    op.drop_column("meetings", "body_id")
    op.drop_column("governance_assignments", "acting_expires_at")
    op.drop_column("governance_assignments", "approved_by")
    op.drop_column("governance_assignments", "initiated_by")
    op.drop_column("governance_assignments", "source_decision_id")
    op.drop_column("governance_assignments", "reason")
    op.drop_column("governance_assignments", "state")
    op.drop_column("governance_assignments", "assignment_type")
    op.drop_column("governance_terms", "source_decision_id")
    op.drop_column("governance_terms", "term_number")
    op.drop_column("governance_positions", "position_type")
    op.drop_column("governance_bodies", "body_type")
    op.drop_column("governance_structures", "constitution_reference_id")
