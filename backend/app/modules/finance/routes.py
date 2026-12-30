from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import require_permission
from app.core.dependencies import get_current_account, get_current_session
from app.core.exceptions import (
    AuthorizationDeniedException,
    ConflictException,
    ResourceNotFoundException,
)
from app.db.session import get_db
from app.models.documents import Document
from app.models.finance import (
    AccountReconciliation,
    ApprovalAssignment,
    ApprovalDecision,
    ApprovalInstance,
    ApprovalPolicy,
    ApprovalPolicyVersion,
    ApprovalStep,
    ContributionAllocation,
    ContributionObligation,
    ExpenseRecord,
    FinancePostingRule,
    FinanceSettings,
    FinancialAccount,
    FinancialAccountClassification,
    FinancialPeriod,
    FinancialPeriodEvent,
    FinancialReceipt,
    FinancialTransaction,
    IncomeRecord,
    JournalEntry,
    JournalLine,
    PaymentExecution,
    PaymentRequest,
    ReconciliationItem,
    TransactionJournalLink,
)
from app.models.identity import User
from app.models.members import ContributionRecord, Member, MemberAccount
from app.models.notifications import Notification
from app.models.operations import Project
from app.models.organizations import Organization, OrganizationMembership
from app.modules.finance.service import (
    account_balance,
    account_normal_balance,
    add_finance_audit,
    add_outstanding_contribution_notification,
    attach_financial_documents,
    create_posting,
    create_reversal,
    existing_idempotent_response,
    money_text,
    organization_currency,
    parse_amount,
    remember_idempotent_response,
    validate_currency,
)
from app.schemas.finance import (
    ApprovalDecisionRequest,
    ApprovalPolicyCreateRequest,
    ContributionAllocationRequest,
    ContributionCreateRequest,
    ContributionObligationCreateRequest,
    ContributionVerificationRequest,
    ExpenseCreateRequest,
    FinanceSettingsRequest,
    FinancialAccountCreateRequest,
    FinancialPeriodCreateRequest,
    IncomeCreateRequest,
    PaymentExecutionRequest,
    PaymentRequestCreateRequest,
    PeriodReopenRequest,
    PostingRuleRequest,
    ReconciliationCreateRequest,
    ReconciliationDecisionRequest,
    ReconciliationItemCreateRequest,
    ReconciliationMatchRequest,
    ReversalRequest,
)

router = APIRouter(tags=["Finance"])


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def _payload_dict(payload: Any) -> dict[str, Any]:
    return payload.model_dump(mode="json")


def _amount(value: Decimal | str) -> str:
    return money_text(Decimal(value))


async def _check_idempotency(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    operation: str,
    key: str,
    payload: Any,
) -> dict[str, Any] | None:
    return await existing_idempotent_response(
        db,
        organization_id,
        actor_id,
        operation,
        key,
        _payload_dict(payload),
    )


def _remember(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    operation: str,
    key: str,
    payload: Any,
    resource_type: str,
    resource_id: UUID,
    response: dict[str, Any],
) -> None:
    remember_idempotent_response(
        db,
        organization_id,
        actor_id,
        operation,
        key,
        _payload_dict(payload),
        resource_type,
        resource_id,
        response,
    )


async def _validate_document_ids(
    db: AsyncSession, organization_id: UUID, document_ids: list[UUID]
) -> None:
    if not document_ids:
        return
    if len(set(document_ids)) != len(document_ids):
        raise ConflictException("A supporting document may be listed only once.")
    count = await db.scalar(
        select(func.count(Document.id)).where(
            Document.organization_id == organization_id,
            Document.id.in_(document_ids),
            Document.status == "active",
        )
    )
    if count != len(document_ids):
        raise ResourceNotFoundException()


@router.get(
    "/organizations/{organization_id}/finance/settings",
)
async def get_finance_settings(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    settings = await db.scalar(
        select(FinanceSettings).where(
            FinanceSettings.organization_id == organization.id
        )
    )
    return {
        "data": None
        if settings is None
        else {
            "accounting_basis": settings.accounting_basis,
            "functional_currency": organization.currency_code,
            "updated_at": settings.updated_at.isoformat(),
        }
    }


@router.put(
    "/organizations/{organization_id}/finance/settings",
    dependencies=[Depends(get_current_session)],
)
async def set_finance_settings(
    organization_id: UUID,
    payload: FinanceSettingsRequest,
    request: Request,
    organization: Organization = Depends(require_permission("finance:configure")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    existing_entry = await db.scalar(
        select(JournalEntry.id)
        .where(JournalEntry.organization_id == organization.id)
        .limit(1)
    )
    if existing_entry is not None:
        raise ConflictException(
            "Accounting basis cannot change after the first journal entry."
        )
    setting = await db.scalar(
        select(FinanceSettings)
        .where(FinanceSettings.organization_id == organization.id)
        .with_for_update()
    )
    previous_basis = setting.accounting_basis if setting is not None else None
    if setting is None:
        setting = FinanceSettings(
            organization_id=organization.id,
            accounting_basis=payload.accounting_basis,
            configured_by=account.id,
        )
        db.add(setting)
    else:
        setting.accounting_basis = payload.accounting_basis
        setting.configured_by = account.id
    add_finance_audit(
        db,
        organization.id,
        account.id,
        _request_id(request),
        "finance.settings.update",
        "finance_settings",
        setting.id,
        {"previous_basis": previous_basis, "accounting_basis": payload.accounting_basis},
    )
    await db.commit()
    return {
        "data": {
            "accounting_basis": setting.accounting_basis,
            "functional_currency": organization.currency_code,
        }
    }


@router.get("/organizations/{organization_id}/finance/accounts")
async def list_financial_accounts(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = (FinancialAccount.organization_id == organization.id,)
    total = await db.scalar(
        select(func.count(FinancialAccount.id)).where(*filters)
    )
    rows = (
        await db.scalars(
            select(FinancialAccount)
            .where(*filters)
            .order_by(FinancialAccount.code)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "code": row.code,
                "name": row.name,
                "classification_id": str(row.classification_id),
                "parent_id": str(row.parent_id) if row.parent_id else None,
                "currency": row.currency,
                "status": row.status,
            }
            for row in rows
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.post(
    "/organizations/{organization_id}/finance/accounts",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_financial_account(
    organization_id: UUID,
    payload: FinancialAccountCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("finance:configure")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    classification = await db.scalar(
        select(FinancialAccountClassification).where(
            FinancialAccountClassification.id == payload.classification_id
        )
    )
    if classification is None:
        raise ResourceNotFoundException()
    if payload.parent_id is not None:
        parent = await db.scalar(
            select(FinancialAccount).where(
                FinancialAccount.organization_id == organization.id,
                FinancialAccount.id == payload.parent_id,
                FinancialAccount.status == "active",
            )
        )
        if parent is None:
            raise ResourceNotFoundException()
    currency = await organization_currency(db, organization.id)
    row = FinancialAccount(
        organization_id=organization.id,
        code=payload.code.strip(),
        name=payload.name.strip(),
        classification_id=classification.id,
        parent_id=payload.parent_id,
        currency=currency,
        status="active",
    )
    db.add(row)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictException("The account code is already in use.") from exc
    add_finance_audit(
        db,
        organization.id,
        account.id,
        _request_id(request),
        "finance.account.create",
        "financial_account",
        row.id,
    )
    await db.commit()
    return {
        "data": {
            "id": str(row.id),
            "code": row.code,
            "name": row.name,
            "currency": row.currency,
            "status": row.status,
        }
    }


@router.post(
    "/organizations/{organization_id}/finance/posting-rules",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_finance_posting_rule(
    organization_id: UUID,
    payload: PostingRuleRequest,
    request: Request,
    organization: Organization = Depends(require_permission("finance:configure")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    currency = await organization_currency(db, organization.id)
    accounts = (
        await db.scalars(
            select(FinancialAccount).where(
                FinancialAccount.organization_id == organization.id,
                FinancialAccount.id.in_(
                    (payload.debit_account_id, payload.credit_account_id)
                ),
                FinancialAccount.status == "active",
                FinancialAccount.currency == currency,
            )
        )
    ).all()
    if len(accounts) != 2:
        raise ResourceNotFoundException()
    rule = FinancePostingRule(
        organization_id=organization.id,
        source_type=payload.source_type.strip(),
        debit_account_id=payload.debit_account_id,
        credit_account_id=payload.credit_account_id,
        status="active",
    )
    db.add(rule)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictException("A posting rule already exists for this source type.") from exc
    add_finance_audit(
        db,
        organization.id,
        account.id,
        _request_id(request),
        "finance.posting_rule.create",
        "finance_posting_rule",
        rule.id,
        {"source_type": rule.source_type},
    )
    await db.commit()
    return {"data": {"id": str(rule.id), "source_type": rule.source_type, "status": rule.status}}


@router.get("/organizations/{organization_id}/finance/periods")
async def list_financial_periods(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    periods = (
        await db.scalars(
            select(FinancialPeriod)
            .where(FinancialPeriod.organization_id == organization.id)
            .order_by(FinancialPeriod.period_start.desc())
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "name": row.name,
                "period_start": row.period_start.isoformat(),
                "period_end": row.period_end.isoformat(),
                "status": row.status,
            }
            for row in periods
        ]
    }


@router.post(
    "/organizations/{organization_id}/finance/periods",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_financial_period(
    organization_id: UUID,
    payload: FinancialPeriodCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("finance:configure")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    await db.scalar(
        select(Organization.id)
        .where(Organization.id == organization.id)
        .with_for_update()
    )
    overlaps = await db.scalar(
        select(FinancialPeriod.id).where(
            FinancialPeriod.organization_id == organization.id,
            FinancialPeriod.period_start <= payload.period_end,
            FinancialPeriod.period_end >= payload.period_start,
        )
    )
    if overlaps is not None:
        raise ConflictException("Financial periods may not overlap.")
    row = FinancialPeriod(
        organization_id=organization.id,
        name=payload.name.strip(),
        period_start=payload.period_start,
        period_end=payload.period_end,
        status="open",
    )
    db.add(row)
    await db.flush()
    add_finance_audit(
        db,
        organization.id,
        account.id,
        _request_id(request),
        "finance.period.create",
        "financial_period",
        row.id,
    )
    await db.commit()
    return {"data": {"id": str(row.id), "name": row.name, "status": row.status}}


@router.post(
    "/organizations/{organization_id}/finance/periods/{period_id}/close",
    dependencies=[Depends(get_current_session)],
)
async def close_financial_period(
    organization_id: UUID,
    period_id: UUID,
    request: Request,
    organization: Organization = Depends(require_permission("financial-periods:close")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    period = await db.scalar(
        select(FinancialPeriod)
        .where(
            FinancialPeriod.organization_id == organization.id,
            FinancialPeriod.id == period_id,
        )
        .with_for_update()
    )
    if period is None:
        raise ResourceNotFoundException()
    if period.status != "open":
        raise ConflictException("Only an open financial period can be closed.")
    pending_contribution = await db.scalar(
        select(ContributionRecord.id).where(
            ContributionRecord.organization_id == organization.id,
            ContributionRecord.accounting_date.between(
                period.period_start, period.period_end
            ),
            ContributionRecord.status == "pending_verification",
        ).limit(1)
    )
    pending_income = await db.scalar(
        select(IncomeRecord.id).where(
            IncomeRecord.organization_id == organization.id,
            IncomeRecord.accounting_date.between(
                period.period_start, period.period_end
            ),
            IncomeRecord.status.not_in(["posted", "rejected"]),
        ).limit(1)
    )
    pending_expense = await db.scalar(
        select(ExpenseRecord.id).where(
            ExpenseRecord.organization_id == organization.id,
            ExpenseRecord.accounting_date.between(
                period.period_start, period.period_end
            ),
            ExpenseRecord.status.not_in(["posted", "rejected"]),
        ).limit(1)
    )
    if pending_contribution or pending_income or pending_expense:
        raise ConflictException(
            "The period has financial source records that are not posted or rejected."
        )
    period.status = "closed"
    db.add(
        FinancialPeriodEvent(
            organization_id=organization.id,
            period_id=period.id,
            action="closed",
            changed_by=account.id,
        )
    )
    add_finance_audit(
        db,
        organization.id,
        account.id,
        _request_id(request),
        "finance.period.close",
        "financial_period",
        period.id,
    )
    await db.commit()
    return {"data": {"id": str(period.id), "status": period.status}}


@router.post(
    "/organizations/{organization_id}/finance/periods/{period_id}/reopen",
    dependencies=[Depends(get_current_session)],
)
async def reopen_financial_period(
    organization_id: UUID,
    period_id: UUID,
    payload: PeriodReopenRequest,
    request: Request,
    organization: Organization = Depends(require_permission("financial-periods:close")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    period = await db.scalar(
        select(FinancialPeriod)
        .where(
            FinancialPeriod.organization_id == organization.id,
            FinancialPeriod.id == period_id,
        )
        .with_for_update()
    )
    if period is None:
        raise ResourceNotFoundException()
    if period.status != "closed":
        raise ConflictException("Only a closed period can be reopened.")
    period.status = "open"
    db.add(
        FinancialPeriodEvent(
            organization_id=organization.id,
            period_id=period.id,
            action="reopened",
            reason=payload.reason.strip(),
            changed_by=account.id,
        )
    )
    add_finance_audit(
        db,
        organization.id,
        account.id,
        _request_id(request),
        "finance.period.reopen",
        "financial_period",
        period.id,
        {"reason": payload.reason.strip()},
    )
    await db.commit()
    return {"data": {"id": str(period.id), "status": period.status}}


@router.get("/organizations/{organization_id}/contributions")
async def list_contributions(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    member_id: UUID | None = None,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = [ContributionRecord.organization_id == organization.id]
    if member_id is not None:
        filters.append(ContributionRecord.member_id == member_id)
    total = await db.scalar(
        select(func.count(ContributionRecord.id)).where(*filters)
    )
    rows = (
        await db.scalars(
            select(ContributionRecord)
            .where(*filters)
            .order_by(
                ContributionRecord.accounting_date.desc(),
                ContributionRecord.created_at.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "member_id": str(row.member_id) if row.member_id else None,
                "amount": _amount(row.amount),
                "currency": row.currency,
                "contribution_type": row.contribution_type,
                "accounting_date": row.accounting_date.isoformat(),
                "status": row.status,
                "transaction_id": str(row.transaction_id) if row.transaction_id else None,
            }
            for row in rows
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.post(
    "/organizations/{organization_id}/contributions/obligations",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_contribution_obligation(
    organization_id: UUID,
    payload: ContributionObligationCreateRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("contributions:create")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "contribution.obligation.create",
        idempotency_key, payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    await validate_currency(db, organization.id, payload.currency)
    member = await db.scalar(
        select(Member).where(
            Member.organization_id == organization.id,
            Member.id == payload.member_id,
            Member.status == "active",
        )
    )
    if member is None:
        raise ResourceNotFoundException()
    row = ContributionObligation(
        organization_id=organization.id,
        member_id=member.id,
        amount=parse_amount(payload.amount),
        currency=payload.currency,
        contribution_type=payload.contribution_type.strip(),
        due_date=payload.due_date,
        description=payload.description.strip() if payload.description else None,
        status="due",
        created_by=account.id,
    )
    db.add(row)
    await db.flush()
    await add_outstanding_contribution_notification(
        db, organization.id, member.id, row.id, row.due_date
    )
    response = {
        "id": str(row.id),
        "member_id": str(row.member_id),
        "amount": _amount(row.amount),
        "currency": row.currency,
        "due_date": row.due_date.isoformat(),
        "status": row.status,
    }
    _remember(
        db, organization.id, account.id, "contribution.obligation.create",
        idempotency_key, payload, "contribution_obligation", row.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.contribution.obligation.create", "contribution_obligation",
        row.id, {"member_id": str(member.id), "due_date": row.due_date.isoformat()}
    )
    await db.commit()
    return {"data": response}


@router.get("/organizations/{organization_id}/contributions/obligations")
async def list_contribution_obligations(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    member_id: UUID | None = None,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = [ContributionObligation.organization_id == organization.id]
    if member_id is not None:
        filters.append(ContributionObligation.member_id == member_id)
    total = await db.scalar(
        select(func.count(ContributionObligation.id)).where(*filters)
    )
    rows = (
        await db.scalars(
            select(ContributionObligation)
            .where(*filters)
            .order_by(ContributionObligation.due_date)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    result = []
    for row in rows:
        allocated = await db.scalar(
            select(func.coalesce(func.sum(ContributionAllocation.amount), 0)).where(
                ContributionAllocation.organization_id == organization.id,
                ContributionAllocation.obligation_id == row.id,
            )
        )
        allocated_amount = Decimal(allocated or 0)
        result.append(
            {
                "id": str(row.id),
                "member_id": str(row.member_id),
                "amount": _amount(row.amount),
                "allocated_amount": _amount(allocated_amount),
                "outstanding_amount": _amount(row.amount - allocated_amount),
                "currency": row.currency,
                "contribution_type": row.contribution_type,
                "due_date": row.due_date.isoformat(),
                "status": row.status,
            }
        )
    return {
        "data": result,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.post(
    "/organizations/{organization_id}/contributions",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_contribution(
    organization_id: UUID,
    payload: ContributionCreateRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("contributions:create")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "contribution.create",
        idempotency_key, payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    await validate_currency(db, organization.id, payload.currency)
    if payload.member_id is not None:
        member = await db.scalar(
            select(Member).where(
                Member.organization_id == organization.id,
                Member.id == payload.member_id,
                Member.status == "active",
            )
        )
        if member is None:
            raise ResourceNotFoundException()
    await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
    if payload.external_reference:
        duplicate = await db.scalar(
            select(ContributionRecord.id).where(
                ContributionRecord.organization_id == organization.id,
                ContributionRecord.external_reference == payload.external_reference.strip(),
            )
        )
        if duplicate is not None:
            raise ConflictException("This contribution reference is already recorded.")
    row = ContributionRecord(
        organization_id=organization.id,
        member_id=payload.member_id,
        amount=parse_amount(payload.amount),
        currency=payload.currency,
        contribution_type=payload.contribution_type.strip(),
        accounting_date=payload.accounting_date,
        description=payload.description.strip() if payload.description else None,
        external_reference=payload.external_reference.strip() if payload.external_reference else None,
        status="pending_verification",
        recorded_by=account.id,
    )
    db.add(row)
    await db.flush()
    await attach_financial_documents(
        db,
        organization.id,
        payload.supporting_document_ids,
        relation_type="contribution",
        source_field="contribution_id",
        source_id=row.id,
    )
    response = {
        "id": str(row.id),
        "status": row.status,
        "amount": _amount(row.amount),
        "currency": row.currency,
        "accounting_date": row.accounting_date.isoformat(),
    }
    _remember(
        db, organization.id, account.id, "contribution.create",
        idempotency_key, payload, "contribution_record", row.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.contribution.record", "contribution_record", row.id,
        {"status": row.status, "member_id": str(row.member_id) if row.member_id else None}
    )
    await db.commit()
    return {"data": response}


@router.post(
    "/organizations/{organization_id}/contributions/{contribution_id}/verification",
    dependencies=[Depends(get_current_session)],
)
async def verify_contribution(
    organization_id: UUID,
    contribution_id: UUID,
    payload: ContributionVerificationRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("contributions:verify")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "contribution.verify",
        idempotency_key, payload.model_dump(mode="json") | {"contribution_id": str(contribution_id)}
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    row = await db.scalar(
        select(ContributionRecord)
        .where(
            ContributionRecord.organization_id == organization.id,
            ContributionRecord.id == contribution_id,
        )
        .with_for_update()
    )
    if row is None:
        raise ResourceNotFoundException()
    if row.status != "pending_verification":
        raise ConflictException("Only pending contributions can be verified.")
    if row.recorded_by == account.id:
        raise AuthorizationDeniedException()
    if payload.decision == "rejected":
        row.status = "rejected"
        add_finance_audit(
            db, organization.id, account.id, _request_id(request),
            "finance.contribution.reject", "contribution_record", row.id,
            {"reason": payload.reason}
        )
        response = {"id": str(row.id), "status": row.status}
    else:
        await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
        transaction, entry = await create_posting(
            db,
            organization_id=organization.id,
            actor_id=account.id,
            request_id=_request_id(request),
            source=row,
            source_type=f"contribution:{row.contribution_type}",
            amount=row.amount,
            currency=row.currency,
            accounting_date=row.accounting_date,
            description=row.description or f"Contribution: {row.contribution_type}",
        )
        await attach_financial_documents(
            db, organization.id, payload.supporting_document_ids,
            relation_type="contribution_verification",
            source_field="transaction_id", source_id=transaction.id
        )
        response = {
            "id": str(row.id),
            "status": row.status,
            "transaction_id": str(transaction.id),
            "journal_entry_id": str(entry.id),
        }
        if row.member_id is not None:
            member_accounts = await db.scalars(
                select(OrganizationMembership.user_id)
                .join(
                    MemberAccount,
                    (MemberAccount.user_id == OrganizationMembership.user_id)
                    & (MemberAccount.organization_id == OrganizationMembership.organization_id),
                )
                .where(
                    OrganizationMembership.organization_id == organization.id,
                    OrganizationMembership.status == "active",
                    MemberAccount.member_id == row.member_id,
                    MemberAccount.status == "active",
                )
            )
            for member_user_id in member_accounts:
                db.add(
                    Notification(
                        organization_id=organization.id,
                        user_id=member_user_id,
                        title="Contribution received",
                        body="A contribution record was verified by your organization.",
                        payload={"event": "finance.contribution_received", "contribution_id": str(row.id)},
                    )
                )
    _remember(
        db, organization.id, account.id, "contribution.verify",
        idempotency_key,
        payload.model_dump(mode="json") | {"contribution_id": str(contribution_id)},
        "contribution_record", row.id, response
    )
    await db.commit()
    return {"data": response}


@router.post(
    "/organizations/{organization_id}/contributions/{contribution_id}/allocations",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def allocate_contribution(
    organization_id: UUID,
    contribution_id: UUID,
    payload: ContributionAllocationRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("contributions:create")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "contribution.allocate",
        idempotency_key, payload.model_dump(mode="json") | {"contribution_id": str(contribution_id)}
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    contribution = await db.scalar(
        select(ContributionRecord)
        .where(
            ContributionRecord.organization_id == organization.id,
            ContributionRecord.id == contribution_id,
        )
        .with_for_update()
    )
    obligation = await db.scalar(
        select(ContributionObligation)
        .where(
            ContributionObligation.organization_id == organization.id,
            ContributionObligation.id == payload.obligation_id,
        )
        .with_for_update()
    )
    if contribution is None or obligation is None:
        raise ResourceNotFoundException()
    if contribution.status != "posted" or obligation.status in ("waived", "cancelled"):
        raise ConflictException("Only posted contributions can satisfy an active obligation.")
    if contribution.member_id != obligation.member_id or contribution.currency != obligation.currency:
        raise ConflictException("Contribution and obligation member/currency must match.")
    amount = parse_amount(payload.amount)
    already_allocated = await db.scalar(
        select(func.coalesce(func.sum(ContributionAllocation.amount), 0)).where(
            ContributionAllocation.organization_id == organization.id,
            ContributionAllocation.contribution_id == contribution.id,
        )
    )
    obligation_allocated = await db.scalar(
        select(func.coalesce(func.sum(ContributionAllocation.amount), 0)).where(
            ContributionAllocation.organization_id == organization.id,
            ContributionAllocation.obligation_id == obligation.id,
        )
    )
    contribution_allocated = Decimal(already_allocated or 0)
    obligation_allocated_amount = Decimal(obligation_allocated or 0)
    if contribution_allocated + amount > contribution.amount:
        raise ConflictException("Allocations exceed the posted contribution amount.")
    if obligation_allocated_amount + amount > obligation.amount:
        raise ConflictException("Allocations exceed the expected contribution amount.")
    row = ContributionAllocation(
        organization_id=organization.id,
        contribution_id=contribution.id,
        obligation_id=obligation.id,
        amount=amount,
    )
    db.add(row)
    await db.flush()
    new_obligation_total = obligation_allocated_amount + amount
    obligation.status = "satisfied" if new_obligation_total == obligation.amount else "partially_satisfied"
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.contribution.allocate", "contribution_allocation", row.id,
        {"contribution_id": str(contribution.id), "obligation_id": str(obligation.id), "amount": _amount(amount)}
    )
    response = {"id": str(row.id), "amount": _amount(amount), "obligation_status": obligation.status}
    _remember(
        db, organization.id, account.id, "contribution.allocate",
        idempotency_key,
        payload.model_dump(mode="json") | {"contribution_id": str(contribution_id)},
        "contribution_allocation", row.id, response
    )
    await db.commit()
    return {"data": response}


@router.post(
    "/organizations/{organization_id}/contributions/{contribution_id}/receipts",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def issue_contribution_receipt(
    organization_id: UUID,
    contribution_id: UUID,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("receipts:issue")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    payload = {"contribution_id": str(contribution_id)}
    replay = await _check_idempotency(
        db, organization.id, account.id, "contribution.receipt.issue",
        idempotency_key, payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    contribution = await db.scalar(
        select(ContributionRecord).where(
            ContributionRecord.organization_id == organization.id,
            ContributionRecord.id == contribution_id,
            ContributionRecord.status == "posted",
        )
    )
    if contribution is None:
        raise ResourceNotFoundException()
    existing = await db.scalar(
        select(FinancialReceipt.id).where(
            FinancialReceipt.organization_id == organization.id,
            FinancialReceipt.contribution_id == contribution.id,
        )
    )
    if existing is not None:
        raise ConflictException("A receipt has already been issued for this contribution.")
    row = FinancialReceipt(
        organization_id=organization.id,
        contribution_id=contribution.id,
        receipt_number=f"RCP-{uuid4().hex.upper()}",
        issued_at=datetime.now(UTC),
        issued_by=account.id,
        status="issued",
    )
    db.add(row)
    await db.flush()
    response = {
        "id": str(row.id),
        "receipt_number": row.receipt_number,
        "issued_at": row.issued_at.isoformat(),
        "status": row.status,
    }
    _remember(
        db, organization.id, account.id, "contribution.receipt.issue",
        idempotency_key, payload, "financial_receipt", row.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.receipt.issue", "financial_receipt", row.id,
        {"contribution_id": str(contribution.id)}
    )
    await db.commit()
    return {"data": response}


@router.get("/organizations/{organization_id}/contributions/{contribution_id}/receipts")
async def list_contribution_receipts(
    organization_id: UUID,
    contribution_id: UUID,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    receipts = (
        await db.scalars(
            select(FinancialReceipt)
            .where(
                FinancialReceipt.organization_id == organization.id,
                FinancialReceipt.contribution_id == contribution_id,
            )
            .order_by(FinancialReceipt.created_at)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "receipt_number": row.receipt_number,
                "issued_at": row.issued_at.isoformat(),
                "status": row.status,
            }
            for row in receipts
        ]
    }


@router.get(
    "/organizations/{organization_id}/members/{member_id}/financial-statement"
)
async def member_financial_statement(
    organization_id: UUID,
    member_id: UUID,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    member = await db.scalar(
        select(Member).where(
            Member.organization_id == organization.id,
            Member.id == member_id,
        )
    )
    if member is None:
        raise ResourceNotFoundException()
    contributions = (
        await db.scalars(
            select(ContributionRecord)
            .where(
                ContributionRecord.organization_id == organization.id,
                ContributionRecord.member_id == member.id,
            )
            .order_by(ContributionRecord.accounting_date)
        )
    ).all()
    obligations = (
        await db.scalars(
            select(ContributionObligation)
            .where(
                ContributionObligation.organization_id == organization.id,
                ContributionObligation.member_id == member.id,
            )
            .order_by(ContributionObligation.due_date)
        )
    ).all()
    contribution_data = [
        {
            "id": str(row.id),
            "amount": _amount(row.amount),
            "currency": row.currency,
            "contribution_type": row.contribution_type,
            "accounting_date": row.accounting_date.isoformat(),
            "status": row.status,
        }
        for row in contributions
    ]
    obligation_data = []
    for row in obligations:
        allocated = await db.scalar(
            select(func.coalesce(func.sum(ContributionAllocation.amount), 0)).where(
                ContributionAllocation.organization_id == organization.id,
                ContributionAllocation.obligation_id == row.id,
            )
        )
        allocated_amount = Decimal(allocated or 0)
        outstanding = (
            Decimal(0)
            if row.status in {"waived", "cancelled"}
            else row.amount - allocated_amount
        )
        obligation_data.append(
            {
                "id": str(row.id),
                "amount": _amount(row.amount),
                "allocated_amount": _amount(allocated_amount),
                "outstanding_amount": _amount(outstanding),
                "currency": row.currency,
                "due_date": row.due_date.isoformat(),
                "status": row.status,
            }
        )
    return {
        "data": {
            "member_id": str(member.id),
            "contributions": contribution_data,
            "obligations": obligation_data,
        }
    }


@router.get("/organizations/{organization_id}/finance/income")
async def list_income_records(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = (IncomeRecord.organization_id == organization.id,)
    total = await db.scalar(select(func.count(IncomeRecord.id)).where(*filters))
    rows = (
        await db.scalars(
            select(IncomeRecord)
            .where(*filters)
            .order_by(IncomeRecord.accounting_date.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "amount": _amount(row.amount),
                "currency": row.currency,
                "source_type": row.source_type,
                "description": row.description,
                "accounting_date": row.accounting_date.isoformat(),
                "status": row.status,
                "transaction_id": str(row.transaction_id) if row.transaction_id else None,
            }
            for row in rows
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.post(
    "/organizations/{organization_id}/finance/transactions/income",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_income_record(
    organization_id: UUID,
    payload: IncomeCreateRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("income:create")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "income.create", idempotency_key, payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    await validate_currency(db, organization.id, payload.currency)
    await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
    if payload.external_reference:
        duplicate = await db.scalar(
            select(IncomeRecord.id).where(
                IncomeRecord.organization_id == organization.id,
                IncomeRecord.external_reference == payload.external_reference.strip(),
            )
        )
        if duplicate is not None:
            raise ConflictException("This income reference is already recorded.")
    row = IncomeRecord(
        organization_id=organization.id,
        amount=parse_amount(payload.amount),
        currency=payload.currency,
        source_type=payload.source_type.strip(),
        accounting_date=payload.accounting_date,
        description=payload.description.strip(),
        status="pending_verification",
        external_reference=payload.external_reference.strip() if payload.external_reference else None,
        recorded_by=account.id,
    )
    db.add(row)
    await db.flush()
    await attach_financial_documents(
        db, organization.id, payload.supporting_document_ids,
        relation_type="income", source_field="income_record_id", source_id=row.id
    )
    response = {
        "id": str(row.id),
        "status": row.status,
        "amount": _amount(row.amount),
        "currency": row.currency,
    }
    _remember(
        db, organization.id, account.id, "income.create", idempotency_key,
        payload, "income_record", row.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.income.record", "income_record", row.id,
        {"source_type": row.source_type, "status": row.status}
    )
    await db.commit()
    return {"data": response}


@router.post(
    "/organizations/{organization_id}/finance/income/{income_id}/verification",
    dependencies=[Depends(get_current_session)],
)
async def verify_income_record(
    organization_id: UUID,
    income_id: UUID,
    payload: ContributionVerificationRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("contributions:verify")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    idempotency_payload = payload.model_dump(mode="json") | {"income_id": str(income_id)}
    replay = await existing_idempotent_response(
        db, organization.id, account.id, "income.verify", idempotency_key, idempotency_payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    row = await db.scalar(
        select(IncomeRecord)
        .where(IncomeRecord.organization_id == organization.id, IncomeRecord.id == income_id)
        .with_for_update()
    )
    if row is None:
        raise ResourceNotFoundException()
    if row.status != "pending_verification":
        raise ConflictException("Only pending income records can be verified.")
    if row.recorded_by == account.id:
        raise AuthorizationDeniedException()
    if payload.decision == "rejected":
        row.status = "rejected"
        response = {"id": str(row.id), "status": row.status}
        add_finance_audit(
            db, organization.id, account.id, _request_id(request),
            "finance.income.reject", "income_record", row.id, {"reason": payload.reason}
        )
    else:
        await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
        transaction, entry = await create_posting(
            db, organization_id=organization.id, actor_id=account.id,
            request_id=_request_id(request), source=row,
            source_type=f"income:{row.source_type}", amount=row.amount,
            currency=row.currency, accounting_date=row.accounting_date,
            description=f"Income: {row.source_type}",
        )
        await attach_financial_documents(
            db, organization.id, payload.supporting_document_ids,
            relation_type="income_verification", source_field="transaction_id",
            source_id=transaction.id
        )
        response = {
            "id": str(row.id), "status": row.status,
            "transaction_id": str(transaction.id), "journal_entry_id": str(entry.id)
        }
    remember_idempotent_response(
        db, organization.id, account.id, "income.verify", idempotency_key,
        idempotency_payload, "income_record", row.id, response
    )
    await db.commit()
    return {"data": response}


@router.get("/organizations/{organization_id}/finance/expenses")
async def list_expense_records(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = (ExpenseRecord.organization_id == organization.id,)
    total = await db.scalar(select(func.count(ExpenseRecord.id)).where(*filters))
    rows = (
        await db.scalars(
            select(ExpenseRecord)
            .where(*filters)
            .order_by(ExpenseRecord.accounting_date.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "amount": _amount(row.amount),
                "currency": row.currency,
                "expense_type": row.expense_type,
                "accounting_date": row.accounting_date.isoformat(),
                "status": row.status,
                "transaction_id": str(row.transaction_id) if row.transaction_id else None,
            }
            for row in rows
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.post(
    "/organizations/{organization_id}/finance/transactions/expense",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_expense_record(
    organization_id: UUID,
    payload: ExpenseCreateRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("expenses:create")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "expense.create", idempotency_key, payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    await validate_currency(db, organization.id, payload.currency)
    await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
    if payload.external_reference:
        duplicate = await db.scalar(
            select(ExpenseRecord.id).where(
                ExpenseRecord.organization_id == organization.id,
                ExpenseRecord.external_reference == payload.external_reference.strip(),
            )
        )
        if duplicate is not None:
            raise ConflictException("This expense reference is already recorded.")
    row = ExpenseRecord(
        organization_id=organization.id,
        amount=parse_amount(payload.amount),
        currency=payload.currency,
        expense_type=payload.expense_type.strip(),
        accounting_date=payload.accounting_date,
        description=payload.description.strip(),
        status="pending_verification",
        external_reference=payload.external_reference.strip() if payload.external_reference else None,
        recorded_by=account.id,
    )
    db.add(row)
    await db.flush()
    await attach_financial_documents(
        db, organization.id, payload.supporting_document_ids,
        relation_type="expense", source_field="expense_record_id", source_id=row.id
    )
    response = {
        "id": str(row.id), "status": row.status,
        "amount": _amount(row.amount), "currency": row.currency,
    }
    _remember(
        db, organization.id, account.id, "expense.create", idempotency_key,
        payload, "expense_record", row.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.expense.record", "expense_record", row.id,
        {"expense_type": row.expense_type, "status": row.status}
    )
    await db.commit()
    return {"data": response}


@router.post(
    "/organizations/{organization_id}/finance/expenses/{expense_id}/verification",
    dependencies=[Depends(get_current_session)],
)
async def verify_expense_record(
    organization_id: UUID,
    expense_id: UUID,
    payload: ContributionVerificationRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("contributions:verify")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    idempotency_payload = payload.model_dump(mode="json") | {"expense_id": str(expense_id)}
    replay = await existing_idempotent_response(
        db, organization.id, account.id, "expense.verify", idempotency_key, idempotency_payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    row = await db.scalar(
        select(ExpenseRecord)
        .where(ExpenseRecord.organization_id == organization.id, ExpenseRecord.id == expense_id)
        .with_for_update()
    )
    if row is None:
        raise ResourceNotFoundException()
    if row.status != "pending_verification":
        raise ConflictException("Only pending expense records can be verified.")
    if row.recorded_by == account.id:
        raise AuthorizationDeniedException()
    if payload.decision == "rejected":
        row.status = "rejected"
        response = {"id": str(row.id), "status": row.status}
        add_finance_audit(
            db, organization.id, account.id, _request_id(request),
            "finance.expense.reject", "expense_record", row.id, {"reason": payload.reason}
        )
    else:
        await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
        transaction, entry = await create_posting(
            db, organization_id=organization.id, actor_id=account.id,
            request_id=_request_id(request), source=row,
            source_type=f"expense:{row.expense_type}", amount=row.amount,
            currency=row.currency, accounting_date=row.accounting_date,
            description=row.description or f"Expense: {row.expense_type}",
        )
        await attach_financial_documents(
            db, organization.id, payload.supporting_document_ids,
            relation_type="expense_verification", source_field="transaction_id",
            source_id=transaction.id
        )
        response = {
            "id": str(row.id), "status": row.status,
            "transaction_id": str(transaction.id), "journal_entry_id": str(entry.id)
        }
    remember_idempotent_response(
        db, organization.id, account.id, "expense.verify", idempotency_key,
        idempotency_payload, "expense_record", row.id, response
    )
    await db.commit()
    return {"data": response}


@router.get("/organizations/{organization_id}/payments/requests")
async def list_payment_requests(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = (PaymentRequest.organization_id == organization.id,)
    total = await db.scalar(select(func.count(PaymentRequest.id)).where(*filters))
    rows = (
        await db.scalars(
            select(PaymentRequest)
            .where(*filters)
            .order_by(PaymentRequest.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "amount": _amount(row.amount),
                "currency": row.currency,
                "purpose": row.purpose,
                "request_date": row.request_date.isoformat(),
                "status": row.status,
                "requested_by": str(row.requested_by),
            }
            for row in rows
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.get("/organizations/{organization_id}/payments")
async def list_payment_executions(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = (PaymentExecution.organization_id == organization.id,)
    total = await db.scalar(select(func.count(PaymentExecution.id)).where(*filters))
    rows = (
        await db.execute(
            select(PaymentExecution, PaymentRequest)
            .join(
                PaymentRequest,
                (PaymentRequest.organization_id == PaymentExecution.organization_id)
                & (PaymentRequest.id == PaymentExecution.payment_request_id),
            )
            .where(*filters)
            .order_by(PaymentExecution.executed_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(execution.id),
                "payment_request_id": str(payment.id),
                "amount": _amount(payment.amount),
                "currency": payment.currency,
                "executed_at": execution.executed_at.isoformat(),
                "payment_method": execution.payment_method,
                "reference": execution.reference,
                "status": execution.status,
                "transaction_id": str(execution.transaction_id)
                if execution.transaction_id else None,
            }
            for execution, payment in rows
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.get("/organizations/{organization_id}/finance/transactions")
async def list_financial_transactions(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = (FinancialTransaction.organization_id == organization.id,)
    total = await db.scalar(select(func.count(FinancialTransaction.id)).where(*filters))
    rows = (
        await db.scalars(
            select(FinancialTransaction)
            .where(*filters)
            .order_by(
                FinancialTransaction.accounting_date.desc(),
                FinancialTransaction.created_at.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "accounting_date": row.accounting_date.isoformat(),
                "amount": _amount(row.amount),
                "currency": row.currency,
                "description": row.description,
                "project_id": str(row.project_id) if row.project_id else None,
                "status": row.status,
                "posted_at": row.posted_at.isoformat() if row.posted_at else None,
            }
            for row in rows
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.post(
    "/organizations/{organization_id}/payments/requests",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_payment_request(
    organization_id: UUID,
    payload: PaymentRequestCreateRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("payments:request")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "payment_request.create",
        idempotency_key, payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    await validate_currency(db, organization.id, payload.currency)
    await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
    if payload.project_id is not None:
        project = await db.scalar(
            select(Project.id).where(
                Project.organization_id == organization.id,
                Project.id == payload.project_id,
            )
        )
        if project is None:
            raise ResourceNotFoundException()
    row = PaymentRequest(
        organization_id=organization.id,
        amount=parse_amount(payload.amount),
        currency=payload.currency,
        purpose=payload.purpose.strip(),
        request_date=payload.request_date,
        project_id=payload.project_id,
        requested_by=account.id,
        status="draft",
    )
    db.add(row)
    await db.flush()
    await attach_financial_documents(
        db, organization.id, payload.supporting_document_ids,
        relation_type="payment_request", source_field="payment_request_id",
        source_id=row.id
    )
    response = {
        "id": str(row.id),
        "status": row.status,
        "amount": _amount(row.amount),
        "currency": row.currency,
    }
    _remember(
        db, organization.id, account.id, "payment_request.create",
        idempotency_key, payload, "payment_request", row.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.payment_request.create", "payment_request", row.id,
        {"amount": _amount(row.amount), "currency": row.currency}
    )
    await db.commit()
    return {"data": response}


@router.post(
    "/organizations/{organization_id}/approval-policies",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_finance_approval_policy(
    organization_id: UUID,
    payload: ApprovalPolicyCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("finance:configure")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    await db.scalar(
        select(Organization.id)
        .where(Organization.id == organization.id)
        .with_for_update()
    )
    active_policy = await db.scalar(
        select(ApprovalPolicy.id).where(
            ApprovalPolicy.organization_id == organization.id,
            ApprovalPolicy.status == "active",
        )
    )
    if active_policy is not None:
        raise ConflictException("Only one active finance approval policy is supported.")
    approver_ids = {
        approver_id
        for stage in payload.stages
        for approver_id in stage.approver_user_ids
    }
    active_members = (
        await db.scalars(
            select(OrganizationMembership.user_id).where(
                OrganizationMembership.organization_id == organization.id,
                OrganizationMembership.user_id.in_(approver_ids),
                OrganizationMembership.status == "active",
            )
        )
    ).all()
    if set(active_members) != approver_ids:
        raise ConflictException("Every approver must be an active organization member.")
    rules = {
        "stages": [
            {
                "approver_user_ids": [str(user_id) for user_id in stage.approver_user_ids],
                "required_approvals": stage.required_approvals,
            }
            for stage in payload.stages
        ]
    }
    policy = ApprovalPolicy(
        organization_id=organization.id,
        name=payload.name.strip(),
        status="active",
    )
    db.add(policy)
    await db.flush()
    version = ApprovalPolicyVersion(
        organization_id=organization.id,
        policy_id=policy.id,
        version=1,
        rules=rules,
        status="active",
    )
    db.add(version)
    await db.flush()
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.approval_policy.create", "approval_policy", policy.id,
        {"policy_version_id": str(version.id), "stage_count": len(rules["stages"])}
    )
    await db.commit()
    return {
        "data": {
            "id": str(policy.id),
            "version_id": str(version.id),
            "name": policy.name,
            "status": policy.status,
        }
    }


@router.post(
    "/organizations/{organization_id}/payments/requests/{request_id}/submit",
    dependencies=[Depends(get_current_session)],
)
async def submit_payment_request(
    organization_id: UUID,
    request_id: UUID,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("payments:request")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    payload = {"request_id": str(request_id)}
    replay = await existing_idempotent_response(
        db, organization.id, account.id, "payment_request.submit",
        idempotency_key, payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    payment = await db.scalar(
        select(PaymentRequest)
        .where(
            PaymentRequest.organization_id == organization.id,
            PaymentRequest.id == request_id,
        )
        .with_for_update()
    )
    if payment is None:
        raise ResourceNotFoundException()
    if payment.requested_by != account.id:
        raise AuthorizationDeniedException()
    if payment.status != "draft":
        raise ConflictException("Only a draft payment request can be submitted.")
    policy_version = await db.scalar(
        select(ApprovalPolicyVersion)
        .join(
            ApprovalPolicy,
            (ApprovalPolicy.organization_id == ApprovalPolicyVersion.organization_id)
            & (ApprovalPolicy.id == ApprovalPolicyVersion.policy_id),
        )
        .where(
            ApprovalPolicyVersion.organization_id == organization.id,
            ApprovalPolicyVersion.status == "active",
            ApprovalPolicy.status == "active",
        )
        .with_for_update()
    )
    if policy_version is None:
        raise ConflictException(
            "An approved finance approval policy is required before submission."
        )
    stages_data = policy_version.rules.get("stages")
    if not isinstance(stages_data, list) or not stages_data:
        raise ConflictException("The active approval policy has no valid stages.")
    instance = ApprovalInstance(
        organization_id=organization.id,
        policy_version_id=policy_version.id,
        request_type="payment_request",
        request_id=payment.id,
        status="pending",
    )
    db.add(instance)
    await db.flush()
    assignments_created: list[tuple[UUID, int]] = []
    for sequence, stage_data in enumerate(stages_data, start=1):
        if not isinstance(stage_data, dict):
            raise ConflictException("The active approval policy is invalid.")
        users = stage_data.get("approver_user_ids")
        required = stage_data.get("required_approvals")
        if (
            not isinstance(users, list)
            or not users
            or not isinstance(required, int)
            or required < 1
            or required > len(set(users))
        ):
            raise ConflictException("The active approval policy is invalid.")
        user_ids = [UUID(user_id) for user_id in users]
        memberships = (
            await db.scalars(
                select(OrganizationMembership.user_id).where(
                    OrganizationMembership.organization_id == organization.id,
                    OrganizationMembership.user_id.in_(user_ids),
                    OrganizationMembership.status == "active",
                )
            )
        ).all()
        if set(memberships) != set(user_ids):
            raise ConflictException("The active policy contains an inactive approver.")
        step = ApprovalStep(
            organization_id=organization.id,
            approval_instance_id=instance.id,
            sequence=sequence,
            stage_type="sequential",
            status="active" if sequence == 1 else "pending",
        )
        db.add(step)
        await db.flush()
        for user_id in user_ids:
            assignment = ApprovalAssignment(
                organization_id=organization.id,
                approval_step_id=step.id,
                assignee_user_id=user_id,
                status="pending",
            )
            db.add(assignment)
            assignments_created.append((user_id, sequence))
    payment.status = "pending_approval"
    await db.flush()
    for user_id, sequence in assignments_created:
        if sequence == 1:
            db.add(
                Notification(
                    organization_id=organization.id,
                    user_id=user_id,
                    title="Payment approval requested",
                    body="A payment request is waiting for your decision.",
                    payload={"event": "finance.payment_approval_requested", "request_id": str(payment.id)},
                )
            )
    response = {"id": str(instance.id), "status": instance.status}
    remember_idempotent_response(
        db, organization.id, account.id, "payment_request.submit",
        idempotency_key, payload, "approval_instance", instance.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.payment_request.submit", "payment_request", payment.id,
        {"approval_instance_id": str(instance.id), "policy_version_id": str(policy_version.id)}
    )
    await db.commit()
    return {"data": response}


@router.get("/organizations/{organization_id}/approvals")
async def list_my_finance_approvals(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("approvals:read")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    rows = (
        await db.execute(
            select(ApprovalInstance, PaymentRequest, ApprovalAssignment, ApprovalStep)
            .join(
                PaymentRequest,
                (PaymentRequest.organization_id == ApprovalInstance.organization_id)
                & (PaymentRequest.id == ApprovalInstance.request_id),
            )
            .join(
                ApprovalStep,
                (ApprovalStep.organization_id == ApprovalInstance.organization_id)
                & (ApprovalStep.approval_instance_id == ApprovalInstance.id),
            )
            .join(
                ApprovalAssignment,
                (ApprovalAssignment.organization_id == ApprovalStep.organization_id)
                & (ApprovalAssignment.approval_step_id == ApprovalStep.id),
            )
            .where(
                ApprovalInstance.organization_id == organization.id,
                ApprovalInstance.request_type == "payment_request",
                ApprovalAssignment.assignee_user_id == account.id,
            )
            .order_by(ApprovalInstance.created_at.desc())
        )
    ).all()
    return {
        "data": [
            {
                "id": str(instance.id),
                "request_id": str(payment.id),
                "amount": _amount(payment.amount),
                "currency": payment.currency,
                "purpose": payment.purpose,
                "instance_status": instance.status,
                "assignment_status": assignment.status,
                "step_status": step.status,
            }
            for instance, payment, assignment, step in rows
        ]
    }


@router.post(
    "/organizations/{organization_id}/approvals/{approval_id}/decisions",
    dependencies=[Depends(get_current_session)],
)
async def decide_finance_approval(
    organization_id: UUID,
    approval_id: UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("approvals:decide")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    idempotency_payload = payload.model_dump(mode="json") | {"approval_id": str(approval_id)}
    replay = await existing_idempotent_response(
        db, organization.id, account.id, "approval.decide",
        idempotency_key, idempotency_payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    instance = await db.scalar(
        select(ApprovalInstance)
        .where(
            ApprovalInstance.organization_id == organization.id,
            ApprovalInstance.id == approval_id,
            ApprovalInstance.request_type == "payment_request",
        )
        .with_for_update()
    )
    if instance is None:
        raise ResourceNotFoundException()
    if instance.status != "pending":
        raise ConflictException("This approval is no longer pending.")
    payment = await db.scalar(
        select(PaymentRequest)
        .where(
            PaymentRequest.organization_id == organization.id,
            PaymentRequest.id == instance.request_id,
        )
        .with_for_update()
    )
    if payment is None:
        raise ResourceNotFoundException()
    if payment.requested_by == account.id:
        raise AuthorizationDeniedException()
    step = await db.scalar(
        select(ApprovalStep)
        .where(
            ApprovalStep.organization_id == organization.id,
            ApprovalStep.approval_instance_id == instance.id,
            ApprovalStep.status == "active",
        )
        .with_for_update()
    )
    if step is None:
        raise ConflictException("The approval has no active decision stage.")
    assignment = await db.scalar(
        select(ApprovalAssignment)
        .where(
            ApprovalAssignment.organization_id == organization.id,
            ApprovalAssignment.approval_step_id == step.id,
            ApprovalAssignment.assignee_user_id == account.id,
        )
        .with_for_update()
    )
    if assignment is None:
        raise AuthorizationDeniedException()
    if assignment.status != "pending":
        raise ConflictException("This approval assignment has already been decided.")
    assignment.status = payload.decision
    decision = ApprovalDecision(
        organization_id=organization.id,
        approval_assignment_id=assignment.id,
        decision=payload.decision,
        reason=payload.reason.strip() if payload.reason else None,
        decided_at=datetime.now(UTC),
        decided_by=account.id,
    )
    db.add(decision)
    await db.flush()
    if payload.decision == "rejected":
        instance.status = "rejected"
        payment.status = "rejected"
    else:
        version = await db.scalar(
            select(ApprovalPolicyVersion).where(
                ApprovalPolicyVersion.organization_id == organization.id,
                ApprovalPolicyVersion.id == instance.policy_version_id,
            )
        )
        stages = version.rules.get("stages", []) if version is not None else []
        if step.sequence > len(stages):
            raise ConflictException("The approval policy version is invalid.")
        required = int(stages[step.sequence - 1]["required_approvals"])
        approved_count = await db.scalar(
            select(func.count(ApprovalDecision.id))
            .join(
                ApprovalAssignment,
                (ApprovalAssignment.organization_id == ApprovalDecision.organization_id)
                & (ApprovalAssignment.id == ApprovalDecision.approval_assignment_id),
            )
            .where(
                ApprovalDecision.organization_id == organization.id,
                ApprovalAssignment.approval_step_id == step.id,
                ApprovalDecision.decision == "approved",
            )
        )
        if (approved_count or 0) >= required:
            step.status = "completed"
            next_step = await db.scalar(
                select(ApprovalStep)
                .where(
                    ApprovalStep.organization_id == organization.id,
                    ApprovalStep.approval_instance_id == instance.id,
                    ApprovalStep.sequence == step.sequence + 1,
                )
                .with_for_update()
            )
            if next_step is None:
                instance.status = "approved"
                payment.status = "approved"
            else:
                next_step.status = "active"
                next_assignments = (
                    await db.scalars(
                        select(ApprovalAssignment).where(
                            ApprovalAssignment.organization_id == organization.id,
                            ApprovalAssignment.approval_step_id == next_step.id,
                        )
                    )
                ).all()
                for next_assignment in next_assignments:
                    db.add(
                        Notification(
                            organization_id=organization.id,
                            user_id=next_assignment.assignee_user_id,
                            title="Payment approval requested",
                            body="A payment request is waiting for your decision.",
                            payload={"event": "finance.payment_approval_requested", "request_id": str(payment.id)},
                        )
                    )
        if step.status == "completed":
            remaining_assignments = (
                await db.scalars(
                    select(ApprovalAssignment)
                    .where(
                        ApprovalAssignment.organization_id == organization.id,
                        ApprovalAssignment.approval_step_id == step.id,
                        ApprovalAssignment.status == "pending",
                    )
                    .with_for_update()
                )
            ).all()
            for remaining in remaining_assignments:
                remaining.status = "not_required"
    response = {
        "approval_id": str(instance.id),
        "approval_status": instance.status,
        "payment_status": payment.status,
    }
    remember_idempotent_response(
        db, organization.id, account.id, "approval.decide",
        idempotency_key, idempotency_payload, "approval_instance", instance.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.approval.decision", "approval_instance", instance.id,
        {"decision": payload.decision, "assignment_id": str(assignment.id)}
    )
    db.add(
        Notification(
            organization_id=organization.id,
            user_id=payment.requested_by,
            title="Payment request updated",
            body="A payment request approval decision was recorded.",
            payload={"event": f"finance.payment_{payload.decision}", "request_id": str(payment.id)},
        )
    )
    await db.commit()
    return {"data": response}


@router.post(
    "/organizations/{organization_id}/payments/requests/{request_id}/executions",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def record_payment_execution(
    organization_id: UUID,
    request_id: UUID,
    payload: PaymentExecutionRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("payments:execute")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    replay = await _check_idempotency(
        db, organization.id, account.id, "payment.execute",
        idempotency_key, payload.model_dump(mode="json") | {"request_id": str(request_id)}
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    payment = await db.scalar(
        select(PaymentRequest)
        .where(
            PaymentRequest.organization_id == organization.id,
            PaymentRequest.id == request_id,
        )
        .with_for_update()
    )
    if payment is None:
        raise ResourceNotFoundException()
    if payment.status != "approved":
        raise ConflictException("Only approved payment requests can be executed.")
    if payment.requested_by == account.id:
        raise AuthorizationDeniedException()
    approver = await db.scalar(
        select(ApprovalDecision.id)
        .join(
            ApprovalAssignment,
            (ApprovalAssignment.organization_id == ApprovalDecision.organization_id)
            & (ApprovalAssignment.id == ApprovalDecision.approval_assignment_id),
        )
        .join(
            ApprovalStep,
            (ApprovalStep.organization_id == ApprovalAssignment.organization_id)
            & (ApprovalStep.id == ApprovalAssignment.approval_step_id),
        )
        .join(
            ApprovalInstance,
            (ApprovalInstance.organization_id == ApprovalStep.organization_id)
            & (ApprovalInstance.id == ApprovalStep.approval_instance_id),
        )
        .where(
            ApprovalInstance.organization_id == organization.id,
            ApprovalInstance.request_type == "payment_request",
            ApprovalInstance.request_id == payment.id,
            ApprovalDecision.decided_by == account.id,
        )
    )
    if approver is not None:
        raise AuthorizationDeniedException()
    await _validate_document_ids(db, organization.id, payload.supporting_document_ids)
    executed_at = payload.executed_at.astimezone(UTC)
    if executed_at > datetime.now(UTC):
        raise ConflictException("Payment execution time cannot be in the future.")
    expense = ExpenseRecord(
        organization_id=organization.id,
        amount=payment.amount,
        currency=payment.currency,
        expense_type="payment",
        accounting_date=executed_at.date(),
        description=payment.purpose,
        external_reference=payload.reference.strip(),
        status="pending_verification",
        recorded_by=account.id,
    )
    db.add(expense)
    await db.flush()
    transaction, entry = await create_posting(
        db,
        organization_id=organization.id,
        actor_id=account.id,
        request_id=_request_id(request),
        source=expense,
        source_type="expense:payment",
        amount=payment.amount,
        currency=payment.currency,
        accounting_date=executed_at.date(),
        description=f"Payment execution: {payment.purpose}",
    )
    execution = PaymentExecution(
        organization_id=organization.id,
        payment_request_id=payment.id,
        executed_at=executed_at,
        payment_method=payload.payment_method.strip(),
        reference=payload.reference.strip(),
        executed_by=account.id,
        transaction_id=transaction.id,
        status="posted",
    )
    db.add(execution)
    payment.status = "executed"
    await db.flush()
    await attach_financial_documents(
        db, organization.id, payload.supporting_document_ids,
        relation_type="payment_execution", source_field="transaction_id",
        source_id=transaction.id
    )
    response = {
        "id": str(execution.id),
        "status": execution.status,
        "transaction_id": str(transaction.id),
        "journal_entry_id": str(entry.id),
        "amount": _amount(payment.amount),
        "currency": payment.currency,
    }
    _remember(
        db, organization.id, account.id, "payment.execute",
        idempotency_key,
        payload.model_dump(mode="json") | {"request_id": str(request_id)},
        "payment_execution", execution.id, response
    )
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.payment.execute", "payment_execution", execution.id,
        {"payment_request_id": str(payment.id), "transaction_id": str(transaction.id)}
    )
    db.add(
        Notification(
            organization_id=organization.id,
            user_id=payment.requested_by,
            title="Payment execution recorded",
            body="The organization recorded an external payment execution.",
            payload={"event": "finance.payment_executed", "request_id": str(payment.id)},
        )
    )
    await db.commit()
    return {"data": response}


@router.get(
    "/organizations/{organization_id}/finance/accounts/{account_id}/ledger"
)
async def list_account_ledger(
    organization_id: UUID,
    account_id: UUID,
    through_date: date | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    account = await db.scalar(
        select(FinancialAccount).where(
            FinancialAccount.organization_id == organization.id,
            FinancialAccount.id == account_id,
        )
    )
    if account is None:
        raise ResourceNotFoundException()
    filters = [
        JournalLine.organization_id == organization.id,
        JournalLine.account_id == account.id,
        JournalEntry.status == "posted",
    ]
    if through_date is not None:
        filters.append(JournalEntry.accounting_date <= through_date)
    total = await db.scalar(
        select(func.count(JournalLine.id))
        .join(
            JournalEntry,
            (JournalEntry.organization_id == JournalLine.organization_id)
            & (JournalEntry.id == JournalLine.journal_entry_id),
        )
        .where(*filters)
    )
    rows = (
        await db.execute(
            select(JournalLine, JournalEntry)
            .join(
                JournalEntry,
                (JournalEntry.organization_id == JournalLine.organization_id)
                & (JournalEntry.id == JournalLine.journal_entry_id),
            )
            .where(*filters)
            .order_by(JournalEntry.accounting_date, JournalEntry.created_at)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    balance = (
        await account_balance(db, organization.id, account.id, through_date)
        if through_date is not None
        else await account_balance(db, organization.id, account.id, date.today())
    )
    return {
        "data": [
            {
                "journal_entry_id": str(entry.id),
                "accounting_date": entry.accounting_date.isoformat(),
                "description": entry.description,
                "debit": _amount(line.debit),
                "credit": _amount(line.credit),
                "status": entry.status,
            }
            for line, entry in rows
        ],
        "balance": _amount(balance),
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total or 0,
            "total_pages": ((total or 0) + page_size - 1) // page_size,
        },
    }


@router.get("/organizations/{organization_id}/finance/reports/trial-balance")
async def get_trial_balance(
    organization_id: UUID,
    through_date: date,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    account_rows = (
        await db.execute(
            select(
                FinancialAccount,
                FinancialAccountClassification,
                func.coalesce(
                    func.sum(
                        case(
                            (JournalEntry.id.is_not(None), JournalLine.debit),
                            else_=0,
                        )
                    ),
                    0,
                ).label("total_debit"),
                func.coalesce(
                    func.sum(
                        case(
                            (JournalEntry.id.is_not(None), JournalLine.credit),
                            else_=0,
                        )
                    ),
                    0,
                ).label("total_credit"),
            )
            .join(
                FinancialAccountClassification,
                FinancialAccountClassification.id == FinancialAccount.classification_id,
            )
            .outerjoin(
                JournalLine,
                (JournalLine.organization_id == FinancialAccount.organization_id)
                & (JournalLine.account_id == FinancialAccount.id),
            )
            .outerjoin(
                JournalEntry,
                (JournalEntry.organization_id == JournalLine.organization_id)
                & (JournalEntry.id == JournalLine.journal_entry_id)
                & (JournalEntry.status == "posted")
                & (JournalEntry.accounting_date <= through_date),
            )
            .where(FinancialAccount.organization_id == organization.id)
            .group_by(FinancialAccount.id, FinancialAccountClassification.id)
            .order_by(FinancialAccount.code)
        )
    ).all()
    rows = []
    debit_total = Decimal(0)
    credit_total = Decimal(0)
    for financial_account, classification, debit, credit in account_rows:
        debit_value = Decimal(debit)
        credit_value = Decimal(credit)
        debit_total += debit_value
        credit_total += credit_value
        rows.append(
            {
                "account_id": str(financial_account.id),
                "code": financial_account.code,
                "name": financial_account.name,
                "classification": classification.code,
                "debit": _amount(debit_value),
                "credit": _amount(credit_value),
            }
        )
    return {
        "data": rows,
        "through_date": through_date.isoformat(),
        "totals": {
            "debit": _amount(debit_total),
            "credit": _amount(credit_total),
            "balanced": debit_total == credit_total,
        },
    }


@router.get("/organizations/{organization_id}/finance/reports/income-expenditure")
async def get_income_expenditure_report(
    organization_id: UUID,
    start_date: date,
    end_date: date,
    organization: Organization = Depends(require_permission("finance:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    if end_date < start_date:
        raise ConflictException("End date must not precede start date.")
    rows = (
        await db.execute(
            select(
                FinancialAccount,
                FinancialAccountClassification,
                func.coalesce(func.sum(JournalLine.debit), 0),
                func.coalesce(func.sum(JournalLine.credit), 0),
            )
            .join(
                FinancialAccountClassification,
                FinancialAccountClassification.id == FinancialAccount.classification_id,
            )
            .join(
                JournalLine,
                (JournalLine.organization_id == FinancialAccount.organization_id)
                & (JournalLine.account_id == FinancialAccount.id),
            )
            .join(
                JournalEntry,
                (JournalEntry.organization_id == JournalLine.organization_id)
                & (JournalEntry.id == JournalLine.journal_entry_id),
            )
            .where(
                FinancialAccount.organization_id == organization.id,
                JournalEntry.status == "posted",
                JournalEntry.accounting_date.between(start_date, end_date),
            )
            .group_by(FinancialAccount.id, FinancialAccountClassification.id)
            .order_by(FinancialAccount.code)
        )
    ).all()
    return {
        "data": [
            {
                "account_id": str(financial_account.id),
                "code": financial_account.code,
                "name": financial_account.name,
                "classification": classification.code,
                "debit": _amount(Decimal(debit)),
                "credit": _amount(Decimal(credit)),
                "net_activity": _amount(Decimal(debit) - Decimal(credit)),
            }
            for financial_account, classification, debit, credit in rows
        ],
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "note": "Balances are reported by configured account classification; no statutory format is implied.",
    }


@router.post(
    "/organizations/{organization_id}/finance/transactions/{transaction_id}/reversals",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def reverse_financial_transaction(
    organization_id: UUID,
    transaction_id: UUID,
    payload: ReversalRequest,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
    organization: Organization = Depends(require_permission("transactions:reverse")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    idempotency_payload = payload.model_dump(mode="json") | {
        "transaction_id": str(transaction_id)
    }
    replay = await existing_idempotent_response(
        db, organization.id, account.id, "transaction.reverse",
        idempotency_key, idempotency_payload
    )
    if replay is not None:
        await db.commit()
        return {"data": replay}
    reversal = await create_reversal(
        db,
        organization_id=organization.id,
        actor_id=account.id,
        request_id=_request_id(request),
        transaction_id=transaction_id,
        reason=payload.reason.strip(),
        effective_date=payload.effective_date,
    )
    response = {
        "id": str(reversal.id),
        "status": reversal.status,
        "reversing_entry_id": str(reversal.reversing_entry_id),
        "reversing_transaction_id": str(reversal.reversing_transaction_id),
    }
    remember_idempotent_response(
        db, organization.id, account.id, "transaction.reverse",
        idempotency_key, idempotency_payload, "financial_reversal",
        reversal.id, response
    )
    await db.commit()
    return {"data": response}


@router.get("/organizations/{organization_id}/finance/reconciliations")
async def list_reconciliations(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("reconciliations:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    rows = (
        await db.scalars(
            select(AccountReconciliation)
            .where(AccountReconciliation.organization_id == organization.id)
            .order_by(AccountReconciliation.created_at.desc())
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "account_id": str(row.account_id),
                "period_id": str(row.period_id),
                "statement_balance": _amount(row.statement_balance),
                "book_balance": _amount(row.reconciled_balance),
                "difference": _amount(row.difference),
                "status": row.status,
            }
            for row in rows
        ]
    }


@router.post(
    "/organizations/{organization_id}/finance/reconciliations",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_reconciliation(
    organization_id: UUID,
    payload: ReconciliationCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("reconciliations:create")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    financial_account = await db.scalar(
        select(FinancialAccount).where(
            FinancialAccount.organization_id == organization.id,
            FinancialAccount.id == payload.account_id,
        )
    )
    period = await db.scalar(
        select(FinancialPeriod).where(
            FinancialPeriod.organization_id == organization.id,
            FinancialPeriod.id == payload.period_id,
        )
    )
    if financial_account is None or period is None:
        raise ResourceNotFoundException()
    statement_balance = Decimal(payload.statement_balance).quantize(Decimal("0.0001"))
    book_balance = await account_balance(
        db, organization.id, financial_account.id, period.period_end
    )
    row = AccountReconciliation(
        organization_id=organization.id,
        account_id=financial_account.id,
        period_id=period.id,
        statement_balance=statement_balance,
        reconciled_balance=book_balance,
        difference=statement_balance - book_balance,
        status="draft",
    )
    db.add(row)
    await db.flush()
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.reconciliation.create", "account_reconciliation", row.id,
        {"period_id": str(period.id), "difference": _amount(row.difference)}
    )
    await db.commit()
    return {
        "data": {
            "id": str(row.id),
            "statement_balance": _amount(row.statement_balance),
            "book_balance": _amount(row.reconciled_balance),
            "difference": _amount(row.difference),
            "status": row.status,
        }
    }


@router.get("/organizations/{organization_id}/finance/reconciliations/{reconciliation_id}/items")
async def list_reconciliation_items(
    organization_id: UUID,
    reconciliation_id: UUID,
    organization: Organization = Depends(require_permission("reconciliations:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    reconciliation = await db.scalar(
        select(AccountReconciliation).where(
            AccountReconciliation.organization_id == organization.id,
            AccountReconciliation.id == reconciliation_id,
        )
    )
    if reconciliation is None:
        raise ResourceNotFoundException()
    rows = (
        await db.scalars(
            select(ReconciliationItem)
            .where(
                ReconciliationItem.organization_id == organization.id,
                ReconciliationItem.reconciliation_id == reconciliation.id,
            )
            .order_by(ReconciliationItem.statement_date, ReconciliationItem.created_at)
        )
    ).all()
    return {
        "data": [
            {
                "id": str(row.id),
                "statement_reference": row.statement_reference,
                "statement_date": row.statement_date.isoformat(),
                "amount": _amount(row.amount),
                "description": row.description,
                "matched_transaction_id": str(row.matched_transaction_id)
                if row.matched_transaction_id else None,
                "status": row.status,
            }
            for row in rows
        ]
    }


@router.post(
    "/organizations/{organization_id}/finance/reconciliations/{reconciliation_id}/items",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_session)],
)
async def create_reconciliation_item(
    organization_id: UUID,
    reconciliation_id: UUID,
    payload: ReconciliationItemCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("reconciliations:create")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    reconciliation = await db.scalar(
        select(AccountReconciliation)
        .where(
            AccountReconciliation.organization_id == organization.id,
            AccountReconciliation.id == reconciliation_id,
        )
        .with_for_update()
    )
    if reconciliation is None:
        raise ResourceNotFoundException()
    if reconciliation.status not in ("draft", "discrepancy"):
        raise ConflictException("Only a draft reconciliation can accept statement items.")
    row = ReconciliationItem(
        organization_id=organization.id,
        reconciliation_id=reconciliation.id,
        statement_reference=payload.statement_reference.strip()
        if payload.statement_reference else None,
        statement_date=payload.statement_date,
        amount=Decimal(payload.amount).quantize(Decimal("0.0001")),
        description=payload.description.strip(),
        status="unmatched",
    )
    db.add(row)
    await db.flush()
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.reconciliation.item_record", "reconciliation_item", row.id,
        {"reconciliation_id": str(reconciliation.id)}
    )
    await db.commit()
    return {"data": {"id": str(row.id), "status": row.status}}


@router.post(
    "/organizations/{organization_id}/finance/reconciliations/{reconciliation_id}/items/{item_id}/match",
    dependencies=[Depends(get_current_session)],
)
async def match_reconciliation_item(
    organization_id: UUID,
    reconciliation_id: UUID,
    item_id: UUID,
    payload: ReconciliationMatchRequest,
    request: Request,
    organization: Organization = Depends(require_permission("reconciliations:match")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    reconciliation = await db.scalar(
        select(AccountReconciliation)
        .where(
            AccountReconciliation.organization_id == organization.id,
            AccountReconciliation.id == reconciliation_id,
        )
        .with_for_update()
    )
    item = await db.scalar(
        select(ReconciliationItem)
        .where(
            ReconciliationItem.organization_id == organization.id,
            ReconciliationItem.reconciliation_id == reconciliation_id,
            ReconciliationItem.id == item_id,
        )
        .with_for_update()
    )
    if reconciliation is None or item is None:
        raise ResourceNotFoundException()
    if item.status == "matched":
        raise ConflictException("This statement item is already matched.")
    transaction = await db.scalar(
        select(FinancialTransaction)
        .where(
            FinancialTransaction.organization_id == organization.id,
            FinancialTransaction.id == payload.transaction_id,
            FinancialTransaction.status == "posted",
        )
        .with_for_update()
    )
    if transaction is None:
        raise ResourceNotFoundException()
    duplicate = await db.scalar(
        select(ReconciliationItem.id).where(
            ReconciliationItem.organization_id == organization.id,
            ReconciliationItem.matched_transaction_id == transaction.id,
            ReconciliationItem.id != item.id,
        )
    )
    if duplicate is not None:
        raise ConflictException("This transaction is already matched in a reconciliation.")
    account_lines = (
        await db.execute(
            select(
                func.coalesce(func.sum(JournalLine.debit), 0),
                func.coalesce(func.sum(JournalLine.credit), 0),
            )
            .join(
                TransactionJournalLink,
                (TransactionJournalLink.organization_id == JournalLine.organization_id)
                & (TransactionJournalLink.journal_entry_id == JournalLine.journal_entry_id),
            )
            .where(
                TransactionJournalLink.organization_id == organization.id,
                TransactionJournalLink.transaction_id == transaction.id,
                JournalLine.account_id == reconciliation.account_id,
            )
        )
    ).one()
    effect = Decimal(account_lines[0]) - Decimal(account_lines[1])
    if await account_normal_balance(db, organization.id, reconciliation.account_id) == "credit":
        effect = -effect
    if effect != item.amount:
        raise ConflictException(
            "The transaction's effect on this account does not match the statement amount."
        )
    item.matched_transaction_id = transaction.id
    item.status = "matched"
    unresolved = await db.scalar(
        select(func.count(ReconciliationItem.id)).where(
            ReconciliationItem.organization_id == organization.id,
            ReconciliationItem.reconciliation_id == reconciliation.id,
            ReconciliationItem.id != item.id,
            ReconciliationItem.status != "matched",
        )
    )
    if not unresolved and reconciliation.difference == 0:
        reconciliation.status = "pending_approval"
    elif reconciliation.difference != 0:
        reconciliation.status = "discrepancy"
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.reconciliation.match", "reconciliation_item", item.id,
        {"transaction_id": str(transaction.id)}
    )
    await db.commit()
    return {
        "data": {
            "id": str(item.id),
            "status": item.status,
            "reconciliation_status": reconciliation.status,
        }
    }


@router.post(
    "/organizations/{organization_id}/finance/reconciliations/{reconciliation_id}/decision",
    dependencies=[Depends(get_current_session)],
)
async def decide_reconciliation(
    organization_id: UUID,
    reconciliation_id: UUID,
    payload: ReconciliationDecisionRequest,
    request: Request,
    organization: Organization = Depends(require_permission("reconciliations:approve")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    reconciliation = await db.scalar(
        select(AccountReconciliation)
        .where(
            AccountReconciliation.organization_id == organization.id,
            AccountReconciliation.id == reconciliation_id,
        )
        .with_for_update()
    )
    if reconciliation is None:
        raise ResourceNotFoundException()
    if payload.decision == "rejected":
        if reconciliation.created_by == account.id:
            raise AuthorizationDeniedException()
        reconciliation.status = "discrepancy"
    else:
        if reconciliation.created_by == account.id:
            raise AuthorizationDeniedException()
        unmatched = await db.scalar(
            select(func.count(ReconciliationItem.id)).where(
                ReconciliationItem.organization_id == organization.id,
                ReconciliationItem.reconciliation_id == reconciliation.id,
                ReconciliationItem.status != "matched",
            )
        )
        if reconciliation.difference != 0 or unmatched:
            raise ConflictException(
                "A reconciliation can be approved only when all statement items match and the balance difference is zero."
            )
        reconciliation.status = "reconciled"
        reconciliation.reconciled_at = datetime.now(UTC)
    add_finance_audit(
        db, organization.id, account.id, _request_id(request),
        "finance.reconciliation.decision", "account_reconciliation",
        reconciliation.id,
        {"decision": payload.decision, "reason": payload.reason}
    )
    await db.commit()
    return {"data": {"id": str(reconciliation.id), "status": reconciliation.status}}
