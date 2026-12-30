import hashlib
import json
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ResourceNotFoundException
from app.models.audit import AuditEvent
from app.models.documents import Document
from app.models.finance import (
    ExpenseRecord,
    FinancePostingRule,
    FinanceSettings,
    FinancialAccount,
    FinancialAccountClassification,
    FinancialDocument,
    FinancialIdempotencyRecord,
    FinancialPeriod,
    FinancialReversal,
    FinancialTransaction,
    IncomeRecord,
    JournalEntry,
    JournalLine,
    TransactionJournalLink,
)
from app.models.members import ContributionRecord, MemberAccount
from app.models.notifications import Notification
from app.models.organizations import Organization

FOUR_PLACES = Decimal("0.0001")


def parse_amount(value: str) -> Decimal:
    amount = Decimal(value)
    exponent = amount.as_tuple().exponent
    if (
        not amount.is_finite()
        or amount <= 0
        or not isinstance(exponent, int)
        or exponent < -4
        or amount.adjusted() > 15
    ):
        raise ValueError("Amount must be positive with at most four decimal places.")
    return amount.quantize(FOUR_PLACES)


def money_text(amount: Decimal) -> str:
    return format(amount.quantize(FOUR_PLACES), "f")


def request_hash(payload: dict[str, Any]) -> str:
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


async def existing_idempotent_response(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    operation: str,
    idempotency_key: str,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    lock_key = ":".join(
        (str(organization_id), str(actor_id), operation, idempotency_key)
    )
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_key, 0))"),
        {"lock_key": lock_key},
    )
    record = await db.scalar(
        select(FinancialIdempotencyRecord).where(
            FinancialIdempotencyRecord.organization_id == organization_id,
            FinancialIdempotencyRecord.actor_user_id == actor_id,
            FinancialIdempotencyRecord.operation == operation,
            FinancialIdempotencyRecord.idempotency_key == idempotency_key,
        )
    )
    if record is None:
        return None
    if record.request_hash != request_hash(payload):
        raise ConflictException("The idempotency key was already used with different data.")
    return record.response_data


def remember_idempotent_response(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    operation: str,
    idempotency_key: str,
    payload: dict[str, Any],
    resource_type: str,
    resource_id: UUID,
    response_data: dict[str, Any],
) -> None:
    db.add(
        FinancialIdempotencyRecord(
            organization_id=organization_id,
            actor_user_id=actor_id,
            operation=operation,
            idempotency_key=idempotency_key,
            request_hash=request_hash(payload),
            resource_type=resource_type,
            resource_id=resource_id,
            response_data=response_data,
        )
    )


def add_finance_audit(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    request_id: str,
    action: str,
    resource_type: str,
    resource_id: UUID,
    metadata: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditEvent(
            organization_id=organization_id,
            actor_user_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome="success",
            request_id=request_id,
            metadata=metadata,
        )
    )


async def organization_currency(
    db: AsyncSession, organization_id: UUID
) -> str:
    currency = await db.scalar(
        select(Organization.currency_code).where(Organization.id == organization_id)
    )
    if currency is None:
        raise ResourceNotFoundException()
    return currency


async def validate_currency(
    db: AsyncSession, organization_id: UUID, currency: str
) -> None:
    if currency != await organization_currency(db, organization_id):
        raise ConflictException(
            "The transaction currency must match the organization's functional currency."
        )


async def get_open_period(
    db: AsyncSession,
    organization_id: UUID,
    accounting_date: date,
) -> FinancialPeriod:
    periods = (
        await db.scalars(
            select(FinancialPeriod)
            .where(
                FinancialPeriod.organization_id == organization_id,
                FinancialPeriod.period_start <= accounting_date,
                FinancialPeriod.period_end >= accounting_date,
                FinancialPeriod.status == "open",
            )
            .with_for_update()
        )
    ).all()
    if len(periods) != 1:
        raise ConflictException(
            "Posting requires exactly one open financial period for the accounting date."
        )
    return periods[0]


async def get_posting_rule(
    db: AsyncSession, organization_id: UUID, source_type: str
) -> tuple[FinancialAccount, FinancialAccount]:
    rule = await db.scalar(
        select(FinancePostingRule).where(
            FinancePostingRule.organization_id == organization_id,
            FinancePostingRule.source_type == source_type,
            FinancePostingRule.status == "active",
        )
    )
    if rule is None:
        raise ConflictException(
            f"No active server-side posting rule is configured for {source_type}."
        )
    accounts = (
        await db.scalars(
            select(FinancialAccount).where(
                FinancialAccount.organization_id == organization_id,
                FinancialAccount.id.in_(
                    (rule.debit_account_id, rule.credit_account_id)
                ),
                FinancialAccount.status == "active",
            )
        )
    ).all()
    by_id = {account.id: account for account in accounts}
    debit_account = by_id.get(rule.debit_account_id)
    credit_account = by_id.get(rule.credit_account_id)
    if debit_account is None or credit_account is None:
        raise ConflictException("The posting rule references an unavailable account.")
    currency = await organization_currency(db, organization_id)
    if debit_account.currency != currency or credit_account.currency != currency:
        raise ConflictException(
            "Posting-rule accounts must use the organization's functional currency."
        )
    return debit_account, credit_account


async def create_posting(
    db: AsyncSession,
    *,
    organization_id: UUID,
    actor_id: UUID,
    request_id: str,
    source: ContributionRecord | IncomeRecord | ExpenseRecord,
    source_type: str,
    amount: Decimal,
    currency: str,
    accounting_date: date,
    description: str,
) -> tuple[FinancialTransaction, JournalEntry]:
    settings = await db.scalar(
        select(FinanceSettings).where(
            FinanceSettings.organization_id == organization_id
        )
    )
    if settings is None:
        raise ConflictException(
            "Finance settings must be configured before financial posting."
        )
    if settings.accounting_basis != "cash":
        raise ConflictException(
            "Accrual posting rules require accounting policy approval and are not enabled."
        )
    await validate_currency(db, organization_id, currency)
    period = await get_open_period(db, organization_id, accounting_date)
    debit_account, credit_account = await get_posting_rule(
        db, organization_id, source_type
    )
    now = datetime.now(UTC)
    transaction = FinancialTransaction(
        organization_id=organization_id,
        accounting_date=accounting_date,
        amount=amount,
        currency=currency,
        description=description,
        status="posted",
        posted_at=now,
    )
    entry = JournalEntry(
        organization_id=organization_id,
        period_id=period.id,
        accounting_date=accounting_date,
        posted_at=now,
        description=description,
        status="posted",
    )
    db.add_all((transaction, entry))
    await db.flush()
    db.add_all(
        (
            JournalLine(
                organization_id=organization_id,
                journal_entry_id=entry.id,
                account_id=debit_account.id,
                debit=amount,
                credit=Decimal(0),
            ),
            JournalLine(
                organization_id=organization_id,
                journal_entry_id=entry.id,
                account_id=credit_account.id,
                debit=Decimal(0),
                credit=amount,
            ),
            TransactionJournalLink(
                organization_id=organization_id,
                transaction_id=transaction.id,
                journal_entry_id=entry.id,
            ),
        )
    )
    source.transaction_id = transaction.id
    source.status = "posted"
    if isinstance(source, (ContributionRecord, IncomeRecord, ExpenseRecord)):
        source.verified_by = actor_id
    add_finance_audit(
        db,
        organization_id,
        actor_id,
        request_id,
        "finance.journal.post",
        "journal_entry",
        entry.id,
        {"source_type": source_type, "source_id": str(source.id)},
    )
    return transaction, entry


async def account_normal_balance(
    db: AsyncSession, organization_id: UUID, account_id: UUID
) -> str:
    result = await db.scalar(
        select(FinancialAccountClassification.normal_balance)
        .join(
            FinancialAccount,
            FinancialAccount.classification_id
            == FinancialAccountClassification.id,
        )
        .where(
            FinancialAccount.organization_id == organization_id,
            FinancialAccount.id == account_id,
        )
    )
    if result not in ("debit", "credit"):
        raise ResourceNotFoundException()
    return result


async def account_balance(
    db: AsyncSession,
    organization_id: UUID,
    account_id: UUID,
    through_date: date,
) -> Decimal:
    debit, credit = (
        await db.execute(
            select(
                func.coalesce(func.sum(JournalLine.debit), 0),
                func.coalesce(func.sum(JournalLine.credit), 0),
            )
            .join(
                JournalEntry,
                (JournalEntry.organization_id == JournalLine.organization_id)
                & (JournalEntry.id == JournalLine.journal_entry_id),
            )
            .where(
                JournalLine.organization_id == organization_id,
                JournalLine.account_id == account_id,
                JournalEntry.status == "posted",
                JournalEntry.accounting_date <= through_date,
            )
        )
    ).one()
    balance = Decimal(debit) - Decimal(credit)
    if await account_normal_balance(db, organization_id, account_id) == "credit":
        balance = -balance
    return balance


async def attach_financial_documents(
    db: AsyncSession,
    organization_id: UUID,
    document_ids: list[UUID],
    *,
    relation_type: str,
    source_field: str,
    source_id: UUID,
) -> None:
    if not document_ids:
        return
    if len(set(document_ids)) != len(document_ids):
        raise ConflictException("A supporting document may be attached only once.")
    documents = (
        await db.scalars(
            select(Document).where(
                Document.organization_id == organization_id,
                Document.id.in_(document_ids),
                Document.status == "active",
            )
        )
    ).all()
    if len(documents) != len(document_ids):
        raise ResourceNotFoundException()
    for document_id in document_ids:
        db.add(
            FinancialDocument(
                organization_id=organization_id,
                document_id=document_id,
                relationship_type=relation_type,
                **{source_field: source_id},
            )
        )


async def create_reversal(
    db: AsyncSession,
    *,
    organization_id: UUID,
    actor_id: UUID,
    request_id: str,
    transaction_id: UUID,
    reason: str,
    effective_date: date,
) -> FinancialReversal:
    original = await db.scalar(
        select(FinancialTransaction)
        .where(
            FinancialTransaction.organization_id == organization_id,
            FinancialTransaction.id == transaction_id,
            FinancialTransaction.status == "posted",
        )
        .with_for_update()
    )
    if original is None:
        raise ResourceNotFoundException()
    exists = await db.scalar(
        select(FinancialReversal.id).where(
            FinancialReversal.organization_id == organization_id,
            FinancialReversal.transaction_id == original.id,
        )
    )
    if exists is not None:
        raise ConflictException("This transaction has already been reversed.")
    period = await get_open_period(db, organization_id, effective_date)
    original_entry = await db.scalar(
        select(JournalEntry)
        .join(
            TransactionJournalLink,
            (TransactionJournalLink.organization_id == JournalEntry.organization_id)
            & (TransactionJournalLink.journal_entry_id == JournalEntry.id),
        )
        .where(
            TransactionJournalLink.organization_id == organization_id,
            TransactionJournalLink.transaction_id == original.id,
            JournalEntry.status == "posted",
        )
        .with_for_update()
    )
    if original_entry is None:
        raise ConflictException("The posted transaction has no linked journal entry.")
    original_lines = (
        await db.scalars(
            select(JournalLine).where(
                JournalLine.organization_id == organization_id,
                JournalLine.journal_entry_id == original_entry.id,
            )
        )
    ).all()
    if len(original_lines) < 2:
        raise ConflictException("The original journal entry is not balanced.")
    now = datetime.now(UTC)
    reversing_transaction = FinancialTransaction(
        organization_id=organization_id,
        accounting_date=effective_date,
        amount=original.amount,
        currency=original.currency,
        description=f"Reversal of {original.id}: {reason}",
        status="posted",
        posted_at=now,
    )
    reversing_entry = JournalEntry(
        organization_id=organization_id,
        period_id=period.id,
        accounting_date=effective_date,
        posted_at=now,
        description=f"Reversal of {original.id}: {reason}",
        status="posted",
    )
    db.add_all((reversing_transaction, reversing_entry))
    await db.flush()
    for line in original_lines:
        db.add(
            JournalLine(
                organization_id=organization_id,
                journal_entry_id=reversing_entry.id,
                account_id=line.account_id,
                debit=line.credit,
                credit=line.debit,
            )
        )
    db.add(
        TransactionJournalLink(
            organization_id=organization_id,
            transaction_id=reversing_transaction.id,
            journal_entry_id=reversing_entry.id,
        )
    )
    reversal = FinancialReversal(
        organization_id=organization_id,
        transaction_id=original.id,
        reason=reason,
        effective_date=effective_date,
        reversing_entry_id=reversing_entry.id,
        reversing_transaction_id=reversing_transaction.id,
        status="posted",
        created_by=actor_id,
    )
    db.add(reversal)
    await db.flush()
    add_finance_audit(
        db,
        organization_id,
        actor_id,
        request_id,
        "finance.transaction.reverse",
        "financial_reversal",
        reversal.id,
        {"transaction_id": str(original.id), "reversing_entry_id": str(reversing_entry.id)},
    )
    return reversal


async def add_outstanding_contribution_notification(
    db: AsyncSession,
    organization_id: UUID,
    member_id: UUID,
    obligation_id: UUID,
    due_date: date,
) -> None:
    if due_date > date.today():
        return
    user_ids = (
        await db.scalars(
            select(MemberAccount.user_id).where(
                MemberAccount.organization_id == organization_id,
                MemberAccount.member_id == member_id,
                MemberAccount.status == "active",
            )
        )
    ).all()
    for user_id in user_ids:
        db.add(
            Notification(
                organization_id=organization_id,
                user_id=user_id,
                title="Contribution due",
                body="An expected contribution is due. Contact your organization for details.",
                payload={"event": "finance.contribution_due", "obligation_id": str(obligation_id)},
            )
        )
