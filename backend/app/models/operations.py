from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Project(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "projects"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    objective: Mapped[str | None] = mapped_column(Text)
    scope: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="projects_org_id_key"),
        Index("ix_projects_org_status", "organization_id", "status"),
    )


class ProjectBudget(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "project_budgets"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")


class ProjectBudgetLine(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "project_budget_lines"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    budget_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(20, 4), nullable=False)


class ProjectActivity(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "project_activities"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="planned")


class ProjectParticipation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "project_participation"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    role: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="assigned")


class Beneficiary(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "beneficiaries"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class ProjectBeneficiary(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "project_beneficiaries"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    beneficiary_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class ProjectDocument(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "project_documents"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    document_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class ProjectProgressRecord(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "project_progress_records"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    progress_percentage: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(nullable=False)


class Meeting(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meetings"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(nullable=False)
    ends_at: Mapped[datetime | None]
    body_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    meeting_type: Mapped[str] = mapped_column(String(32), nullable=False, default="general")
    purpose: Mapped[str | None] = mapped_column(Text)
    timezone: Mapped[str] = mapped_column(String(100), nullable=False, default="Africa/Nairobi")
    location: Mapped[str | None] = mapped_column(String(500))
    meeting_method: Mapped[str] = mapped_column(String(32), nullable=False, default="in_person")
    organizer_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="meetings_org_id_key"),
        Index("ix_meetings_org_starts", "organization_id", "starts_at"),
    )


class MeetingAgendaItem(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meeting_agenda_items"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    position: Mapped[int] = mapped_column(nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    presenter_name: Mapped[str | None] = mapped_column(String(200))


class MeetingParticipant(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meeting_participants"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="invited")
    apology_text: Mapped[str | None] = mapped_column(Text)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MeetingAttendance(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meeting_attendance"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    participant_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    attended: Mapped[bool] = mapped_column(nullable=False, default=False)
    attendance_state: Mapped[str] = mapped_column(String(32), nullable=False, default="absent")
    recorded_at: Mapped[datetime | None]
    proxy_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))


class MeetingMinute(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meeting_minutes"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    content_ref: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    revision_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    submitted_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    supersedes_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))


class MeetingResolution(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meeting_resolutions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="recorded")
    motion_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    vote_result_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    quorum_evaluation_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    resolution_number: Mapped[str | None] = mapped_column(String(100))
    approved_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    supersedes_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))


class MeetingActionItem(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meeting_action_items"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    resolution_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    assignee_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    due_date: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    assignee_member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    evidence_requirement: Mapped[str] = mapped_column(String(32), nullable=False, default="none")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))


class GovernanceMotion(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_motions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    agenda_item_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    exact_text: Mapped[str] = mapped_column(Text, nullable=False)
    proposer_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    seconder_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    withdrawn_reason: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_motions_org_id_key"),
        Index("ix_governance_motions_org_meeting_status", "organization_id", "meeting_id", "status"),
    )


class GovernanceMotionAmendment(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_motion_amendments"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    motion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    exact_text: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_motion_amendments_org_id_key"),
    )


class GovernanceQuorumEvaluation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_quorum_evaluations"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    meeting_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    rule_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    rule_version: Mapped[int] = mapped_column(nullable=False, default=1)
    eligible_count: Mapped[int] = mapped_column(nullable=False)
    qualifying_count: Mapped[int] = mapped_column(nullable=False)
    proxy_count: Mapped[int] = mapped_column(nullable=False, default=0)
    result: Mapped[str] = mapped_column(String(32), nullable=False)
    evaluated_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_quorum_evaluations_org_id_key"),
        Index("ix_governance_quorum_evaluations_org_meeting", "organization_id", "meeting_id"),
    )


class GovernanceVoteSession(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_vote_sessions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    motion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    quorum_evaluation_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    rule_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    rule_version: Mapped[int] = mapped_column(nullable=False, default=1)
    voting_method: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    secrecy_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    majority_type: Mapped[str] = mapped_column(String(32), nullable=False, default="simple")
    eligible_voter_count: Mapped[int] = mapped_column(nullable=False)
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    closes_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="configured")
    opened_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    closed_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_vote_sessions_org_id_key"),
        UniqueConstraint("organization_id", "motion_id", name="governance_vote_sessions_org_motion_key"),
        Index("ix_governance_vote_sessions_org_status", "organization_id", "status"),
    )


class GovernanceEligibleVoter(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_eligible_voters"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    vote_session_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_eligible_voters_org_id_key"),
        UniqueConstraint("organization_id", "vote_session_id", "user_id", name="governance_eligible_voters_org_session_user_key"),
    )


class GovernanceBallot(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_ballots"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    vote_session_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    eligible_voter_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    choice: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="valid")
    cast_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    correction_count: Mapped[int] = mapped_column(nullable=False, default=0)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_ballots_org_id_key"),
        UniqueConstraint("organization_id", "vote_session_id", "eligible_voter_id", name="governance_ballots_org_session_voter_key"),
    )


class GovernanceVoteResult(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_vote_results"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    vote_session_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    for_count: Mapped[int] = mapped_column(nullable=False, default=0)
    against_count: Mapped[int] = mapped_column(nullable=False, default=0)
    abstain_count: Mapped[int] = mapped_column(nullable=False, default=0)
    invalid_count: Mapped[int] = mapped_column(nullable=False, default=0)
    eligible_count: Mapped[int] = mapped_column(nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    closed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_vote_results_org_id_key"),
        UniqueConstraint("organization_id", "vote_session_id", name="governance_vote_results_org_session_key"),
    )


class GovernanceActionEvidence(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_action_evidence"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    action_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(32), nullable=False, default="text")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    document_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    submitted_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="submitted")
    reviewed_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_reason: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_action_evidence_org_id_key"),
        Index("ix_governance_action_evidence_org_action", "organization_id", "action_id"),
    )
