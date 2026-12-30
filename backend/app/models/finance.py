from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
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


class FinancialAccountClassification(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_account_classifications"
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    normal_balance: Mapped[str] = mapped_column(String(6), nullable=False)
    __table_args__ = (
        UniqueConstraint("code", name="financial_account_classifications_code_key"),
        CheckConstraint("normal_balance IN ('debit', 'credit')", name="financial_account_classifications_normal_balance_check"),
    )


class FinancialAccount(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_accounts"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    classification_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("financial_account_classifications.id", ondelete="RESTRICT"), nullable=False)
    parent_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="financial_accounts_org_id_key"),
        UniqueConstraint("organization_id", "code", name="financial_accounts_org_code_key"),
        ForeignKeyConstraint(
            ["organization_id", "parent_id"],
            ["financial_accounts.organization_id", "financial_accounts.id"],
            name="financial_accounts_parent_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint("parent_id IS NULL OR parent_id <> id", name="financial_accounts_parent_self_check"),
        Index("ix_financial_accounts_org_status", "organization_id", "status"),
    )


class FinancialPeriod(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_periods"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    period_start: Mapped[date] = mapped_column(nullable=False)
    period_end: Mapped[date] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="financial_periods_org_id_key"),
        UniqueConstraint("organization_id", "period_start", "period_end", name="financial_periods_org_range_key"),
        CheckConstraint("period_end >= period_start", name="financial_periods_range_check"),
    )


class JournalEntry(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "journal_entries"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    period_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    accounting_date: Mapped[date] = mapped_column(nullable=False)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="journal_entries_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "period_id"],
            ["financial_periods.organization_id", "financial_periods.id"],
            name="journal_entries_period_tenant_fk",
            ondelete="RESTRICT",
        ),
        Index("ix_journal_entries_org_date", "organization_id", "accounting_date"),
        Index("ix_journal_entries_org_status", "organization_id", "status"),
    )


class JournalLine(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "journal_lines"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    journal_entry_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    debit: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False, default=0)
    credit: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False, default=0)
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "journal_entry_id"],
            ["journal_entries.organization_id", "journal_entries.id"],
            name="journal_lines_journal_entry_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "account_id"],
            ["financial_accounts.organization_id", "financial_accounts.id"],
            name="journal_lines_account_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint("debit >= 0 AND credit >= 0", name="journal_lines_nonnegative_check"),
        CheckConstraint("(debit > 0 AND credit = 0) OR (credit > 0 AND debit = 0)", name="journal_lines_side_check"),
        Index("ix_journal_lines_entry", "journal_entry_id"),
        Index("ix_journal_lines_org_account", "organization_id", "account_id"),
    )


class FinancialTransaction(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_transactions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    accounting_date: Mapped[date] = mapped_column(nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    project_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="financial_transactions_org_id_key"),
        CheckConstraint("amount >= 0", name="financial_transactions_amount_check"),
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
            name="financial_transactions_project_tenant_fk",
            ondelete="RESTRICT",
        ),
        Index("ix_financial_transactions_org_date", "organization_id", "accounting_date"),
        Index("ix_financial_transactions_org_status", "organization_id", "status"),
    )


class TransactionJournalLink(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "transaction_journal_links"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    journal_entry_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "transaction_id", "journal_entry_id", name="transaction_journal_links_org_transaction_entry_key"),
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="transaction_journal_links_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "journal_entry_id"],
            ["journal_entries.organization_id", "journal_entries.id"],
            name="transaction_journal_links_entry_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class IncomeRecord(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "income_records"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    source_type: Mapped[str] = mapped_column(String(100), nullable=False)
    accounting_date: Mapped[date] = mapped_column(nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="recorded")
    external_reference: Mapped[str | None] = mapped_column(String(200))
    recorded_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    verified_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="income_records_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="income_records_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "verified_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="income_records_verifier_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "recorded_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="income_records_recorder_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount >= 0", name="income_records_amount_check"),
        Index(
            "uq_income_records_org_external_reference",
            "organization_id",
            "external_reference",
            unique=True,
            postgresql_where=external_reference.is_not(None),
        ),
    )


class ExpenseRecord(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "expense_records"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    expense_type: Mapped[str] = mapped_column(String(100), nullable=False)
    accounting_date: Mapped[date] = mapped_column(nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    external_reference: Mapped[str | None] = mapped_column(String(200))
    recorded_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    verified_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="expense_records_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="expense_records_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "verified_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="expense_records_verifier_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "recorded_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="expense_records_recorder_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount >= 0", name="expense_records_amount_check"),
        Index(
            "uq_expense_records_org_external_reference",
            "organization_id",
            "external_reference",
            unique=True,
            postgresql_where=external_reference.is_not(None),
        ),
    )


class PaymentRequest(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "payment_requests"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    request_date: Mapped[date] = mapped_column(nullable=False)
    project_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    requested_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="payment_requests_org_id_key"),
        CheckConstraint("amount >= 0", name="payment_requests_amount_check"),
        ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
            name="payment_requests_project_tenant_fk",
            ondelete="RESTRICT",
        ),
        Index("ix_payment_requests_org_status", "organization_id", "status"),
    )


class PaymentRequestLine(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "payment_request_lines"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    payment_request_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "payment_request_id"],
            ["payment_requests.organization_id", "payment_requests.id"],
            name="payment_request_lines_request_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount >= 0", name="payment_request_lines_amount_check"),
    )


class PaymentExecution(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "payment_executions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    payment_request_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(100), nullable=False)
    reference: Mapped[str] = mapped_column(String(200), nullable=False)
    executed_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="recorded")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="payment_executions_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "payment_request_id"],
            ["payment_requests.organization_id", "payment_requests.id"],
            name="payment_executions_request_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="payment_executions_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "organization_id", "reference", "payment_method",
            name="payment_executions_org_reference_method_key",
        ),
    )


class FinancialAdjustment(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_adjustments"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    effective_date: Mapped[date] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="financial_adjustments_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="financial_adjustments_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class FinancialReversal(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_reversals"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    effective_date: Mapped[date] = mapped_column(nullable=False)
    reversing_entry_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    reversing_transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="posted")
    created_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="financial_reversals_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="financial_reversals_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "reversing_entry_id"],
            ["journal_entries.organization_id", "journal_entries.id"],
            name="financial_reversals_entry_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "reversing_transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="financial_reversals_transaction_link_tenant_fk",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "organization_id",
            "transaction_id",
            name="financial_reversals_org_transaction_key",
        ),
    )


class FinancialDocument(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_documents"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    contribution_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    income_record_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    expense_record_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    payment_request_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    document_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(100), nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="financial_documents_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "document_id"],
            ["documents.organization_id", "documents.id"],
            name="financial_documents_document_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "contribution_id"],
            ["contribution_records.organization_id", "contribution_records.id"],
            name="financial_documents_contribution_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "income_record_id"],
            ["income_records.organization_id", "income_records.id"],
            name="financial_documents_income_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "expense_record_id"],
            ["expense_records.organization_id", "expense_records.id"],
            name="financial_documents_expense_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "payment_request_id"],
            ["payment_requests.organization_id", "payment_requests.id"],
            name="financial_documents_payment_request_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class AccountReconciliation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "account_reconciliations"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    period_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    statement_balance: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    reconciled_balance: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    difference: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    reconciled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "account_id"],
            ["financial_accounts.organization_id", "financial_accounts.id"],
            name="account_reconciliations_account_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "period_id"],
            ["financial_periods.organization_id", "financial_periods.id"],
            name="account_reconciliations_period_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="account_reconciliations_creator_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        UniqueConstraint("organization_id", "account_id", "period_id", name="account_reconciliations_org_account_period_key"),
        UniqueConstraint("organization_id", "id", name="account_reconciliations_org_id_key"),
    )


class ApprovalPolicy(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "approval_policies"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    __table_args__ = (UniqueConstraint("organization_id", "id", name="approval_policies_org_id_key"),)


class ApprovalPolicyVersion(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "approval_policy_versions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    policy_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(nullable=False)
    rules: Mapped[dict] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="approval_policy_versions_org_id_key"),
        UniqueConstraint("policy_id", "version", name="approval_policy_versions_policy_version_key"),
        ForeignKeyConstraint(
            ["organization_id", "policy_id"],
            ["approval_policies.organization_id", "approval_policies.id"],
            name="approval_policy_versions_policy_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class ApprovalInstance(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "approval_instances"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    policy_version_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    request_type: Mapped[str] = mapped_column(String(100), nullable=False)
    request_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="approval_instances_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "policy_version_id"],
            ["approval_policy_versions.organization_id", "approval_policy_versions.id"],
            name="approval_instances_policy_version_tenant_fk",
            ondelete="RESTRICT",
        ),
        Index("ix_approval_instances_org_status", "organization_id", "status"),
    )


class ApprovalStep(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "approval_steps"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    approval_instance_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    sequence: Mapped[int] = mapped_column(nullable=False)
    stage_type: Mapped[str] = mapped_column(String(32), nullable=False, default="sequential")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="approval_steps_org_id_key"),
        UniqueConstraint("organization_id", "approval_instance_id", "sequence", name="approval_steps_org_instance_sequence_key"),
        ForeignKeyConstraint(
            ["organization_id", "approval_instance_id"],
            ["approval_instances.organization_id", "approval_instances.id"],
            name="approval_steps_instance_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class ApprovalAssignment(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "approval_assignments"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    approval_step_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    assignee_user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="approval_assignments_org_id_key"),
        ForeignKeyConstraint(
            ["organization_id", "approval_step_id"],
            ["approval_steps.organization_id", "approval_steps.id"],
            name="approval_assignments_step_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "assignee_user_id"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="approval_assignments_assignee_tenant_fk",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "organization_id", "approval_step_id", "assignee_user_id",
            name="approval_assignments_step_assignee_key",
        ),
    )


class ApprovalDecision(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "approval_decisions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    approval_assignment_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime] = mapped_column(nullable=False)
    decided_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    __table_args__ = (
        CheckConstraint("decision IN ('approved', 'rejected')", name="approval_decisions_decision_check"),
        ForeignKeyConstraint(
            ["organization_id", "approval_assignment_id"],
            ["approval_assignments.organization_id", "approval_assignments.id"],
            name="approval_decisions_assignment_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "decided_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="approval_decisions_actor_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class FinanceSettings(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "finance_settings"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    accounting_basis: Mapped[str] = mapped_column(String(16), nullable=False)
    configured_by: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
    )
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="finance_settings_org_id_key"),
        UniqueConstraint("organization_id", name="finance_settings_org_key"),
        CheckConstraint(
            "accounting_basis IN ('cash', 'accrual')",
            name="finance_settings_accounting_basis_check",
        ),
        ForeignKeyConstraint(
            ["organization_id", "configured_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="finance_settings_configurer_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class FinancePostingRule(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "finance_posting_rules"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(100), nullable=False)
    debit_account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    credit_account_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="finance_posting_rules_org_id_key"),
        UniqueConstraint(
            "organization_id",
            "source_type",
            name="finance_posting_rules_org_source_key",
        ),
        ForeignKeyConstraint(
            ["organization_id", "debit_account_id"],
            ["financial_accounts.organization_id", "financial_accounts.id"],
            name="finance_posting_rules_debit_account_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "credit_account_id"],
            ["financial_accounts.organization_id", "financial_accounts.id"],
            name="finance_posting_rules_credit_account_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "debit_account_id <> credit_account_id",
            name="finance_posting_rules_distinct_accounts_check",
        ),
        CheckConstraint(
            "status IN ('active', 'archived')",
            name="finance_posting_rules_status_check",
        ),
    )


class ContributionObligation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "contribution_obligations"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    member_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    contribution_type: Mapped[str] = mapped_column(String(100), nullable=False)
    due_date: Mapped[date] = mapped_column(nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="due")
    created_by: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
    )
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="contribution_obligations_org_id_key",
        ),
        ForeignKeyConstraint(
            ["organization_id", "member_id"],
            ["members.organization_id", "members.id"],
            name="contribution_obligations_member_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "created_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="contribution_obligations_creator_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount > 0", name="contribution_obligations_amount_check"),
        CheckConstraint(
            "status IN ('due', 'partially_satisfied', 'satisfied', 'waived', 'cancelled')",
            name="contribution_obligations_status_check",
        ),
    )


class ContributionAllocation(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "contribution_allocations"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    contribution_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    obligation_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "contribution_id"],
            ["contribution_records.organization_id", "contribution_records.id"],
            name="contribution_allocations_contribution_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "obligation_id"],
            ["contribution_obligations.organization_id", "contribution_obligations.id"],
            name="contribution_allocations_obligation_tenant_fk",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "organization_id",
            "contribution_id",
            "obligation_id",
            name="contribution_allocations_org_contribution_obligation_key",
        ),
        CheckConstraint("amount > 0", name="contribution_allocations_amount_check"),
    )


class FinancialReceipt(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_receipts"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    contribution_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    receipt_number: Mapped[str] = mapped_column(String(64), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    issued_by: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="issued")
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "contribution_id"],
            ["contribution_records.organization_id", "contribution_records.id"],
            name="financial_receipts_contribution_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "issued_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="financial_receipts_issuer_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "organization_id",
            "receipt_number",
            name="financial_receipts_org_number_key",
        ),
        UniqueConstraint(
            "organization_id",
            "contribution_id",
            name="financial_receipts_org_contribution_key",
        ),
        CheckConstraint(
            "status IN ('issued', 'voided', 'superseded')",
            name="financial_receipts_status_check",
        ),
    )


class FinancialIdempotencyRecord(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_idempotency_records"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
    )
    operation: Mapped[str] = mapped_column(String(100), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(200), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    response_data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "actor_user_id",
            "operation",
            "idempotency_key",
            name="financial_idempotency_scope_key",
        ),
        ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="financial_idempotency_actor_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
    )


class FinancialPeriodEvent(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "financial_period_events"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    period_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    changed_by: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
    )
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "period_id"],
            ["financial_periods.organization_id", "financial_periods.id"],
            name="financial_period_events_period_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "changed_by"],
            ["organization_memberships.organization_id", "organization_memberships.user_id"],
            name="financial_period_events_actor_membership_tenant_fk",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "action IN ('closed', 'reopened', 'locked')",
            name="financial_period_events_action_check",
        ),
    )


class ReconciliationItem(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "reconciliation_items"
    organization_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    reconciliation_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    statement_reference: Mapped[str | None] = mapped_column(String(200))
    statement_date: Mapped[date] = mapped_column(nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    matched_transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unmatched")
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "reconciliation_id"],
            ["account_reconciliations.organization_id", "account_reconciliations.id"],
            name="reconciliation_items_reconciliation_tenant_fk",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "matched_transaction_id"],
            ["financial_transactions.organization_id", "financial_transactions.id"],
            name="reconciliation_items_transaction_tenant_fk",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "organization_id",
            "reconciliation_id",
            "matched_transaction_id",
            name="reconciliation_items_reconciliation_transaction_key",
        ),
        CheckConstraint("amount <> 0", name="reconciliation_items_amount_check"),
        CheckConstraint(
            "status IN ('unmatched', 'matched', 'discrepancy')",
            name="reconciliation_items_status_check",
        ),
    )
