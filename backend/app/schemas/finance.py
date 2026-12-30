from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _validate_amount(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Amounts must be decimal strings.")
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Enter a valid decimal amount.") from exc
    exponent = amount.as_tuple().exponent
    if (
        not amount.is_finite()
        or amount <= 0
        or not isinstance(exponent, int)
        or exponent < -4
        or amount.adjusted() > 15
    ):
        raise ValueError("Amount must be positive with at most four decimal places.")
    return value


class FinanceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FinanceSettingsRequest(FinanceRequest):
    accounting_basis: Literal["cash", "accrual"]


class FinancialAccountCreateRequest(FinanceRequest):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    classification_id: UUID
    parent_id: UUID | None = None


class PostingRuleRequest(FinanceRequest):
    source_type: str = Field(min_length=1, max_length=100)
    debit_account_id: UUID
    credit_account_id: UUID

    @model_validator(mode="after")
    def accounts_must_differ(self) -> "PostingRuleRequest":
        if self.debit_account_id == self.credit_account_id:
            raise ValueError("Debit and credit accounts must differ.")
        return self


class FinancialPeriodCreateRequest(FinanceRequest):
    name: str = Field(min_length=1, max_length=100)
    period_start: date
    period_end: date

    @model_validator(mode="after")
    def dates_must_be_ordered(self) -> "FinancialPeriodCreateRequest":
        if self.period_end < self.period_start:
            raise ValueError("Period end must not precede its start.")
        return self


class PeriodReopenRequest(FinanceRequest):
    reason: str = Field(min_length=1, max_length=4000)


class ContributionObligationCreateRequest(FinanceRequest):
    member_id: UUID
    amount: str = Field(pattern=r"^[0-9]+(?:\.[0-9]{1,4})?$")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    contribution_type: str = Field(min_length=1, max_length=100)
    due_date: date
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, value: str) -> str:
        return _validate_amount(value)


class ContributionCreateRequest(FinanceRequest):
    member_id: UUID | None = None
    amount: str = Field(pattern=r"^[0-9]+(?:\.[0-9]{1,4})?$")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    contribution_type: str = Field(min_length=1, max_length=100)
    accounting_date: date
    description: str | None = Field(default=None, max_length=2000)
    external_reference: str | None = Field(default=None, max_length=200)
    supporting_document_ids: list[UUID] = Field(default_factory=list, max_length=20)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, value: str) -> str:
        return _validate_amount(value)


class ContributionVerificationRequest(FinanceRequest):
    decision: Literal["verified", "rejected"]
    reason: str | None = Field(default=None, max_length=4000)
    supporting_document_ids: list[UUID] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def rejected_requires_reason(self) -> "ContributionVerificationRequest":
        if self.decision == "rejected" and not (self.reason and self.reason.strip()):
            raise ValueError("A rejection reason is required.")
        return self


class ContributionAllocationRequest(FinanceRequest):
    obligation_id: UUID
    amount: str = Field(pattern=r"^[0-9]+(?:\.[0-9]{1,4})?$")

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, value: str) -> str:
        return _validate_amount(value)


class IncomeCreateRequest(FinanceRequest):
    amount: str = Field(pattern=r"^[0-9]+(?:\.[0-9]{1,4})?$")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    accounting_date: date
    source_type: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=2000)
    external_reference: str | None = Field(default=None, max_length=200)
    supporting_document_ids: list[UUID] = Field(default_factory=list, max_length=20)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, value: str) -> str:
        return _validate_amount(value)


class ExpenseCreateRequest(FinanceRequest):
    amount: str = Field(pattern=r"^[0-9]+(?:\.[0-9]{1,4})?$")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    accounting_date: date
    expense_type: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=2000)
    external_reference: str | None = Field(default=None, max_length=200)
    supporting_document_ids: list[UUID] = Field(default_factory=list, max_length=20)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, value: str) -> str:
        return _validate_amount(value)


class PaymentRequestCreateRequest(FinanceRequest):
    amount: str = Field(pattern=r"^[0-9]+(?:\.[0-9]{1,4})?$")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    purpose: str = Field(min_length=1, max_length=2000)
    request_date: date
    project_id: UUID | None = None
    supporting_document_ids: list[UUID] = Field(default_factory=list, max_length=20)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, value: str) -> str:
        return _validate_amount(value)


class PaymentExecutionRequest(FinanceRequest):
    executed_at: datetime
    payment_method: str = Field(min_length=1, max_length=100)
    reference: str = Field(min_length=1, max_length=200)
    supporting_document_ids: list[UUID] = Field(default_factory=list, max_length=20)

    @field_validator("executed_at")
    @classmethod
    def timestamp_must_include_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Execution timestamp must include a timezone.")
        return value


class ApprovalStageRequest(FinanceRequest):
    approver_user_ids: list[UUID] = Field(min_length=1)
    required_approvals: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def required_approvals_must_fit(self) -> "ApprovalStageRequest":
        if self.required_approvals > len(set(self.approver_user_ids)):
            raise ValueError("Required approvals exceed distinct assigned approvers.")
        if len(set(self.approver_user_ids)) != len(self.approver_user_ids):
            raise ValueError("An approver may appear only once in a stage.")
        return self


class ApprovalPolicyCreateRequest(FinanceRequest):
    name: str = Field(min_length=1, max_length=200)
    stages: list[ApprovalStageRequest] = Field(min_length=1, max_length=10)


class ApprovalDecisionRequest(FinanceRequest):
    decision: Literal["approved", "rejected"]
    reason: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def rejected_requires_reason(self) -> "ApprovalDecisionRequest":
        if self.decision == "rejected" and not (self.reason and self.reason.strip()):
            raise ValueError("A rejection reason is required.")
        return self


class ReversalRequest(FinanceRequest):
    reason: str = Field(min_length=1, max_length=4000)
    effective_date: date


class ReconciliationCreateRequest(FinanceRequest):
    account_id: UUID
    period_id: UUID
    statement_balance: str = Field(pattern=r"^-?[0-9]+(?:\.[0-9]{1,4})?$")

    @field_validator("statement_balance")
    @classmethod
    def bounded_statement_balance(cls, value: str) -> str:
        amount = Decimal(value)
        if not amount.is_finite() or amount.adjusted() > 15:
            raise ValueError("Statement balance exceeds supported precision.")
        return value


class ReconciliationItemCreateRequest(FinanceRequest):
    statement_reference: str | None = Field(default=None, max_length=200)
    statement_date: date
    amount: str = Field(pattern=r"^-?[0-9]+(?:\.[0-9]{1,4})?$")
    description: str = Field(min_length=1, max_length=2000)

    @field_validator("amount")
    @classmethod
    def nonzero_amount(cls, value: str) -> str:
        try:
            amount = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError("Enter a valid decimal amount.") from exc
        exponent = amount.as_tuple().exponent
        if (
            not amount.is_finite()
            or amount == 0
            or not isinstance(exponent, int)
            or exponent < -4
            or amount.adjusted() > 15
        ):
            raise ValueError("Statement amount must be a non-zero decimal.")
        return value


class ReconciliationMatchRequest(FinanceRequest):
    transaction_id: UUID


class ReconciliationDecisionRequest(FinanceRequest):
    decision: Literal["approved", "rejected"]
    reason: str | None = Field(default=None, max_length=4000)

    @model_validator(mode="after")
    def rejected_requires_reason(self) -> "ReconciliationDecisionRequest":
        if self.decision == "rejected" and not (self.reason and self.reason.strip()):
            raise ValueError("A rejection reason is required.")
        return self
