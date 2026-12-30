from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class Member(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "members"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    membership_number: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="members_org_id_key"),
        UniqueConstraint("organization_id", "membership_number", name="members_org_membership_number_key"),
        Index("ix_members_org_status", "organization_id", "status"),
    )


class MemberAccount(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "member_accounts"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    member_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (
        UniqueConstraint("organization_id", "member_id", "user_id", name="member_accounts_org_member_user_key"),
    )


class MemberStatusHistory(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "member_status_history"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    member_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32))
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))


class MemberCustomFieldDefinition(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "member_custom_field_definitions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    field_type: Mapped[str] = mapped_column(String(32), nullable=False)
    options: Mapped[dict | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (
        UniqueConstraint("organization_id", "key", name="member_custom_field_definitions_org_key_key"),
    )


class MemberCustomFieldValue(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "member_custom_field_values"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    member_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    field_definition_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    value: Mapped[dict] = mapped_column(JSONB, nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "member_id", "field_definition_id", name="member_custom_field_values_org_member_field_key"),
    )


class ContributionRecord(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "contribution_records"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    member_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    contribution_type: Mapped[str] = mapped_column(String(100), nullable=False)
    accounting_date: Mapped[date] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_verification")
    description: Mapped[str | None] = mapped_column(Text)
    recorded_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    verified_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    external_reference: Mapped[str | None] = mapped_column(String(200))
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "id", name="contribution_records_org_id_key"
        ),
        ForeignKeyConstraint(
            ["organization_id", "member_id"],
            ["members.organization_id", "members.id"],
            name="contribution_records_member_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="contribution_records_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "verified_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="contribution_records_verifier_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "recorded_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="contribution_records_recorder_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount > 0", name="contribution_records_amount_check"),
        Index(
            "ix_contribution_records_org_member_date",
            "organization_id",
            "member_id",
            "accounting_date",
        ),
        Index(
            "uq_contribution_records_org_external_reference",
            "organization_id",
            "external_reference",
            unique=True,
            postgresql_where=external_reference.is_not(None),
        ),
    )
