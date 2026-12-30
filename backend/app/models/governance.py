from datetime import date, datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Policy(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "policies"
    organization_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class PolicyVersion(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "policy_versions"
    organization_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    policy_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("policies.id", ondelete="CASCADE"), nullable=False)
    version: Mapped[int] = mapped_column(nullable=False)
    content_ref: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="policy_versions_org_id_key"),
        UniqueConstraint("policy_id", "version", name="policy_versions_policy_version_key"),
    )


class PolicyAcceptanceRequirement(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "policy_acceptance_requirements"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    policy_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class PolicyAcceptance(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "policy_acceptances"
    organization_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    policy_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    policy_version_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="accepted")
    accepted_at: Mapped[datetime] = mapped_column(nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="policy_acceptances_org_id_key"),
        Index("ix_policy_acceptances_user_org", "user_id", "organization_id"),
    )


class GovernanceStructure(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_structures"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    constitution_reference_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    __table_args__ = (UniqueConstraint("organization_id", "id", name="governance_structures_org_id_key"),)


class GovernanceBody(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_bodies"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    structure_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    body_type: Mapped[str] = mapped_column(String(32), nullable=False, default="committee")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (UniqueConstraint("organization_id", "id", name="governance_bodies_org_id_key"),)


class GovernancePosition(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_positions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    structure_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    position_type: Mapped[str] = mapped_column(String(32), nullable=False, default="position")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (UniqueConstraint("organization_id", "id", name="governance_positions_org_id_key"),)


class GovernanceTerm(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_terms"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    position_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    starts_on: Mapped[date] = mapped_column(nullable=False)
    ends_on: Mapped[date | None]
    term_number: Mapped[int] = mapped_column(nullable=False, default=1)
    source_decision_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled")
    __table_args__ = (UniqueConstraint("organization_id", "id", name="governance_terms_org_id_key"),)


class GovernanceAssignment(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_assignments"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    position_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    membership_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    started_at: Mapped[datetime] = mapped_column(nullable=False)
    ended_at: Mapped[datetime | None]
    assignment_type: Mapped[str] = mapped_column(String(32), nullable=False, default="appointed")
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    reason: Mapped[str | None] = mapped_column(Text)
    source_decision_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    initiated_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    acting_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (UniqueConstraint("organization_id", "id", name="governance_assignments_org_id_key"),)


class GovernanceAssignmentHistory(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_assignment_history"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    assignment_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))


class GovernanceBodyMembership(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_body_memberships"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    body_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    membership_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class GovernanceVacancy(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_vacancies"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    position_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    predecessor_assignment_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    filled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_vacancies_org_id_key"),
        Index("ix_governance_vacancies_org_status", "organization_id", "status"),
    )


class GovernanceAppointmentRequest(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_appointment_requests"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    position_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    term_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    membership_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    assignment_type: Mapped[str] = mapped_column(String(32), nullable=False, default="appointed")
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_decision_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    initiated_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    approved_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    reason: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_appointment_requests_org_id_key"),
        Index("ix_governance_appointment_requests_org_state", "organization_id", "state"),
    )


class QuorumRule(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "governance_quorum_rules"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    meeting_type: Mapped[str] = mapped_column(String(32), nullable=False, default="general")
    eligibility_source: Mapped[str] = mapped_column(String(32), nullable=False, default="active_members")
    minimum_count: Mapped[int | None]
    minimum_percentage: Mapped[float | None]
    proxies_count: Mapped[bool] = mapped_column(nullable=False, default=False)
    apologies_count: Mapped[bool] = mapped_column(nullable=False, default=False)
    quorum_loss_action: Mapped[str] = mapped_column(String(32), nullable=False, default="suspend")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    rules: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="governance_quorum_rules_org_id_key"),
        UniqueConstraint("organization_id", "name", name="governance_quorum_rules_org_name_key"),
    )
