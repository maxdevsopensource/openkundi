import pytest
from pydantic import ValidationError

from app.modules.authorization.catalog import PERMISSIONS_BY_KEY
from app.modules.finance.routes import router
from app.modules.finance.service import parse_amount
from app.schemas.finance import (
    ApprovalStageRequest,
    ContributionCreateRequest,
    ReconciliationItemCreateRequest,
)


def test_money_inputs_are_bounded_decimal_strings() -> None:
    request = ContributionCreateRequest(
        amount="125.2300",
        currency="KES",
        contribution_type="member contribution",
        accounting_date="2026-03-01",
    )

    assert parse_amount(request.amount) == parse_amount("125.2300")
    with pytest.raises(ValidationError):
        ContributionCreateRequest(
            amount="10000000000000000.0000",
            currency="KES",
            contribution_type="member contribution",
            accounting_date="2026-03-01",
        )
    with pytest.raises(ValidationError):
        ReconciliationItemCreateRequest(
            statement_date="2026-03-01",
            amount="1.00001",
            description="Statement item",
        )


def test_approval_stage_rejects_duplicate_assignees() -> None:
    from uuid import uuid4

    approver = uuid4()
    with pytest.raises(ValidationError):
        ApprovalStageRequest(
            approver_user_ids=[approver, approver],
            required_approvals=1,
        )


def test_finance_permissions_remain_inactive() -> None:
    proposed_permissions = {
        "finance:read",
        "finance:configure",
        "contributions:create",
        "contributions:verify",
        "income:create",
        "expenses:create",
        "payments:request",
        "payments:execute",
        "approvals:read",
        "approvals:decide",
        "transactions:reverse",
        "reconciliations:read",
        "reconciliations:create",
        "reconciliations:match",
        "reconciliations:approve",
    }

    assert proposed_permissions.isdisjoint(PERMISSIONS_BY_KEY)


def test_finance_routes_do_not_accept_manual_journal_lines() -> None:
    paths = {route.path for route in router.routes}

    assert "/organizations/{organization_id}/finance/transactions/income" in paths
    assert (
        "/organizations/{organization_id}/finance/transactions/{transaction_id}/reversals"
        in paths
    )
    assert "/organizations/{organization_id}/finance/journal-entries" not in paths
