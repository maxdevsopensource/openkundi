"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { apiData, ApiError, createIdempotencyKey } from "@/lib/api";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Feedback } from "@/components/ui/feedback";
import { Icon } from "@/components/ui/icon";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { StatusBadge } from "@/components/ui/status-badge";

type Account = { id: string; code: string; name: string; currency: string; status: string };
type Period = { id: string; name: string; period_start: string; period_end: string; status: string };
type Contribution = { id: string; amount: string; currency: string; contribution_type: string; accounting_date: string; status: string };
type Obligation = { id: string; amount: string; allocated_amount: string; outstanding_amount: string; currency: string; due_date: string; status: string };
type Income = { id: string; amount: string; currency: string; source_type: string; accounting_date: string; status: string; description?: string };
type Expense = { id: string; amount: string; currency: string; expense_type: string; accounting_date: string; status: string; transaction_id: string | null };
type PaymentRequest = { id: string; amount: string; currency: string; purpose: string; request_date: string; status: string; requested_by: string };
type PaymentExecution = { id: string; payment_request_id: string; amount: string; currency: string; executed_at: string; payment_method: string; reference: string; status: string };
type Transaction = { id: string; accounting_date: string; amount: string; currency: string; description: string; status: string; posted_at: string | null };
type Approval = { id: string; request_id: string; amount: string; currency: string; purpose: string; instance_status: string; assignment_status: string; step_status: string };
type Reconciliation = { id: string; account_id: string; period_id: string; statement_balance: string; book_balance: string; difference: string; status: string };
type TrialRow = { account_id: string; code: string; name: string; classification: string; debit: string; credit: string };
type LedgerBalance = { accountId: string; balance: string };

type Tab = "overview" | "contributions" | "payments" | "accounting" | "reconciliation";

const tabs: Array<{ id: Tab; label: string }> = [
  { id: "overview", label: "Overview" },
  { id: "contributions", label: "Contributions & income" },
  { id: "payments", label: "Payments" },
  { id: "accounting", label: "Accounting" },
  { id: "reconciliation", label: "Reconciliation" },
];

function formValue(form: HTMLFormElement, name: string): string {
  return String(new FormData(form).get(name) ?? "").trim();
}

function statusTone(status: string): "neutral" | "success" | "warning" | "danger" {
  if (["posted", "verified", "approved", "executed", "reconciled", "issued", "active", "closed"].includes(status)) return "success";
  if (["pending_verification", "pending", "pending_approval", "draft", "open", "due", "partially_satisfied"].includes(status)) return "warning";
  if (["rejected", "cancelled", "reversed", "discrepancy"].includes(status)) return "danger";
  return "neutral";
}

function formatDate(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat("en-KE", {
    year: "numeric",
    month: "short",
    day: "numeric",
  }).format(date);
}

function formatMoney(amount: string, currency: string): string {
  const numeric = Number(amount);
  if (!Number.isFinite(numeric)) return `${currency} ${amount}`;
  return new Intl.NumberFormat("en-KE", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 4,
  }).format(numeric);
}

export function FinanceWorkspace() {
  const { selectedOrganization, permissions } = useWorkspace();
  const [tab, setTab] = useState<Tab>("overview");
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ kind: "success" | "error"; text: string } | null>(null);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [periods, setPeriods] = useState<Period[]>([]);
  const [contributions, setContributions] = useState<Contribution[]>([]);
  const [obligations, setObligations] = useState<Obligation[]>([]);
  const [income, setIncome] = useState<Income[]>([]);
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [payments, setPayments] = useState<PaymentRequest[]>([]);
  const [executions, setExecutions] = useState<PaymentExecution[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [reconciliations, setReconciliations] = useState<Reconciliation[]>([]);
  const [trialRows, setTrialRows] = useState<TrialRow[]>([]);
  const [trialTotal, setTrialTotal] = useState<{ debit: string; credit: string; balanced: boolean } | null>(null);
  const [ledgerBalances, setLedgerBalances] = useState<LedgerBalance[]>([]);

  const refresh = useCallback(async () => {
    if (!selectedOrganization) return;
    const canRead = permissions.has("finance:read");
    if (!canRead) {
      setAccounts([]);
      setPeriods([]);
      setContributions([]);
      setObligations([]);
      setIncome([]);
      setExpenses([]);
      setPayments([]);
      setExecutions([]);
      setTransactions([]);
      setApprovals([]);
      setReconciliations([]);
      setTrialRows([]);
      setLedgerBalances([]);
      setLoadError(null);
      return;
    }

    setLoading(true);
    setLoadError(null);
    const orgId = selectedOrganization.id;
    async function optional<T>(path: string): Promise<T[] | T> {
      try {
        const response = await apiData<T[] | T>(path);
        return response.data;
      } catch (caught) {
        if (caught instanceof ApiError && (caught.status === 403 || caught.status === 404)) return [] as T[];
        throw caught;
      }
    }
    try {
      const [settingsResult, accountResult, periodResult, contributionResult, obligationResult, incomeResult, expenseResult, paymentResult, executionResult, transactionResult, reconciliationResult] =
        await Promise.all([
          optional<Record<string, unknown>>(`/organizations/${orgId}/finance/settings`),
          optional<Account>(`/organizations/${orgId}/finance/accounts`),
          optional<Period>(`/organizations/${orgId}/finance/periods`),
          optional<Contribution>(`/organizations/${orgId}/contributions`),
          optional<Obligation>(`/organizations/${orgId}/contributions/obligations`),
          optional<Income>(`/organizations/${orgId}/finance/income`),
          optional<Expense>(`/organizations/${orgId}/finance/expenses`),
          optional<PaymentRequest>(`/organizations/${orgId}/payments/requests`),
          optional<PaymentExecution>(`/organizations/${orgId}/payments`),
          optional<Transaction>(`/organizations/${orgId}/finance/transactions`),
          optional<Reconciliation>(`/organizations/${orgId}/finance/reconciliations`),
        ]);
      void settingsResult;
      const accountList = Array.isArray(accountResult) ? accountResult : [];
      setAccounts(accountList);
      setPeriods(Array.isArray(periodResult) ? periodResult : []);
      setContributions(Array.isArray(contributionResult) ? contributionResult : []);
      setObligations(Array.isArray(obligationResult) ? obligationResult : []);
      setIncome(Array.isArray(incomeResult) ? incomeResult : []);
      setExpenses(Array.isArray(expenseResult) ? expenseResult : []);
      setPayments(Array.isArray(paymentResult) ? paymentResult : []);
      setExecutions(Array.isArray(executionResult) ? executionResult : []);
      setTransactions(Array.isArray(transactionResult) ? transactionResult : []);
      setReconciliations(Array.isArray(reconciliationResult) ? reconciliationResult : []);

      if (permissions.has("approvals:read")) {
        try {
          const response = await apiData<Approval[]>(`/organizations/${orgId}/approvals`);
          setApprovals(response.data);
        } catch {
          setApprovals([]);
        }
      }

      const today = new Date().toISOString().slice(0, 10);
      try {
        const trial = await apiData<{ data: TrialRow[]; totals: { debit: string; credit: string; balanced: boolean } }>(
          `/organizations/${orgId}/finance/reports/trial-balance?through_date=${today}`,
        );
        setTrialRows(trial.data.data);
        setTrialTotal(trial.data.totals);
      } catch (caught) {
        if (!(caught instanceof ApiError && caught.status === 403)) setTrialRows([]);
      }

      const balances = await Promise.all(accountList.slice(0, 8).map(async (item) => {
        try {
          const ledger = await apiData<{ balance: string }>(
            `/organizations/${orgId}/finance/accounts/${item.id}/ledger?through_date=${today}`,
          );
          return { accountId: item.id, balance: ledger.data.balance };
        } catch {
          return { accountId: item.id, balance: "Unavailable" };
        }
      }));
      setLedgerBalances(balances);
    } catch (caught) {
      setLoadError(caught instanceof Error ? caught.message : "Financial information could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [permissions, selectedOrganization]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function perform(operation: () => Promise<unknown>, message: string, form?: HTMLFormElement) {
    setBusy(true);
    setFeedback(null);
    try {
      await operation();
      form?.reset();
      setFeedback({ kind: "success", text: message });
      await refresh();
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "The financial operation could not be completed.",
      });
    } finally {
      setBusy(false);
    }
  }

  if (!selectedOrganization) {
    return (
      <EmptyState
        description="Select an organization before viewing financial records."
        icon="building"
        title="Choose an organization"
      />
    );
  }

  if (!permissions.has("finance:read")) {
    return (
      <div className="page-stack">
        <section className="page-heading">
          <div>
            <p className="eyebrow">{selectedOrganization.name}</p>
            <h1>Finance</h1>
            <p className="page-heading__description">Financial records and approval workflows for this organization.</p>
          </div>
        </section>
        <Card>
          <EmptyState
            description="Finance permissions have not been activated for this organization. No financial data has been requested."
            icon="finance"
            title="Finance access pending"
            action={<StatusBadge tone="warning">Policy approval required</StatusBadge>}
          />
        </Card>
      </div>
    );
  }

  async function submitContribution(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedOrganization || !permissions.has("contributions:create")) return;
    const form = event.currentTarget;
    const memberId = formValue(form, "member_id");
    const externalReference = formValue(form, "external_reference");
    await perform(() => apiData(
      `/organizations/${selectedOrganization.id}/contributions`,
      {
        method: "POST",
        headers: { "Idempotency-Key": createIdempotencyKey() },
        body: JSON.stringify({
          amount: formValue(form, "amount"),
          currency: formValue(form, "currency"),
          contribution_type: formValue(form, "contribution_type"),
          accounting_date: formValue(form, "accounting_date"),
          member_id: memberId || null,
          description: formValue(form, "description") || null,
          external_reference: externalReference || null,
          supporting_document_ids: [],
        }),
      },
    ).then((response) => response.data), "Contribution submitted for verification.", form);
  }

  async function submitIncome(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedOrganization || !permissions.has("income:create")) return;
    const form = event.currentTarget;
    await perform(() => apiData(
      `/organizations/${selectedOrganization.id}/finance/transactions/income`,
      {
        method: "POST",
        headers: { "Idempotency-Key": createIdempotencyKey() },
        body: JSON.stringify({
          amount: formValue(form, "amount"),
          currency: formValue(form, "currency"),
          accounting_date: formValue(form, "accounting_date"),
          source_type: formValue(form, "source_type"),
          description: formValue(form, "description"),
          supporting_document_ids: [],
        }),
      },
    ).then((response) => response.data), "Income record submitted.", form);
  }

  async function submitExpense(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedOrganization || !permissions.has("expenses:create")) return;
    const form = event.currentTarget;
    await perform(() => apiData(
      `/organizations/${selectedOrganization.id}/finance/transactions/expense`,
      {
        method: "POST",
        headers: { "Idempotency-Key": createIdempotencyKey() },
        body: JSON.stringify({
          amount: formValue(form, "amount"),
          currency: formValue(form, "currency"),
          accounting_date: formValue(form, "accounting_date"),
          expense_type: formValue(form, "expense_type"),
          description: formValue(form, "description"),
          supporting_document_ids: [],
        }),
      },
    ).then((response) => response.data), "Expense record submitted.", form);
  }

  async function submitPayment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedOrganization || !permissions.has("payments:request")) return;
    const form = event.currentTarget;
    await perform(() => apiData(
      `/organizations/${selectedOrganization.id}/payments/requests`,
      {
        method: "POST",
        headers: { "Idempotency-Key": createIdempotencyKey() },
        body: JSON.stringify({
          amount: formValue(form, "amount"),
          currency: formValue(form, "currency"),
          purpose: formValue(form, "purpose"),
          request_date: formValue(form, "request_date"),
          project_id: null,
          supporting_document_ids: [],
        }),
      },
    ).then((response) => response.data), "Payment request created.", form);
  }

  async function submitApproval(requestId: string, decision: "approved" | "rejected") {
    if (!selectedOrganization || !permissions.has("approvals:decide")) return;
    await perform(() => apiData(
      `/organizations/${selectedOrganization.id}/approvals/${requestId}/decisions`,
      {
        method: "POST",
        headers: { "Idempotency-Key": createIdempotencyKey() },
        body: JSON.stringify({
          decision,
          reason: decision === "rejected" ? "Rejected from the finance workspace." : null,
        }),
      },
    ).then((response) => response.data), decision === "approved" ? "Approval recorded." : "Payment rejected.");
  }

  async function submitReversal(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedOrganization || !permissions.has("transactions:reverse")) return;
    const form = event.currentTarget;
    const transactionId = formValue(form, "transaction_id");
    await perform(() => apiData(
      `/organizations/${selectedOrganization.id}/finance/transactions/${transactionId}/reversals`,
      {
        method: "POST",
        headers: { "Idempotency-Key": createIdempotencyKey() },
        body: JSON.stringify({
          reason: formValue(form, "reason"),
          effective_date: formValue(form, "effective_date"),
        }),
      },
    ).then((response) => response.data), "Transaction reversal created.", form);
  }

  async function submitReconciliation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedOrganization || !permissions.has("reconciliations:create")) return;
    const form = event.currentTarget;
    await perform(() => apiData(
      `/organizations/${selectedOrganization.id}/finance/reconciliations`,
      {
        method: "POST",
        body: JSON.stringify({
          account_id: formValue(form, "account_id"),
          period_id: formValue(form, "period_id"),
          statement_balance: formValue(form, "statement_balance"),
        }),
      },
    ).then((response) => response.data), "Reconciliation created.", form);
  }

  const canContribute = permissions.has("contributions:create");
  const canRecordIncome = permissions.has("income:create");
  const canRecordExpense = permissions.has("expenses:create");
  const canRequestPayment = permissions.has("payments:request");
  const canReverse = permissions.has("transactions:reverse");
  const canReconcile = permissions.has("reconciliations:create");

  return (
    <div className="page-stack finance-workspace">
      <section className="page-heading">
        <div>
          <p className="eyebrow">{selectedOrganization.name}</p>
          <h1>Finance</h1>
          <p className="page-heading__description">
            Track financial records, approvals and accounting information for this organization.
          </p>
        </div>
        <Button
          className="button--secondary"
          disabled={loading || busy}
          onClick={() => void refresh()}
          type="button"
          variant="secondary"
        >
          <Icon name="activity" size={16} />
          Refresh
        </Button>
      </section>

      {loadError && <Feedback kind="error">{loadError}</Feedback>}
      {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}

      <div className="finance-tabs" role="tablist" aria-label="Finance sections">
        {tabs.map((item) => (
          <button
            aria-selected={tab === item.id}
            className={`finance-tab${tab === item.id ? " finance-tab--active" : ""}`}
            key={item.id}
            onClick={() => setTab(item.id)}
            role="tab"
            type="button"
          >
            {item.label}
          </button>
        ))}
      </div>

      {loading ? (
        <Card><OpenKundiLoader label="Loading financial records" /></Card>
      ) : (
        <>
          {tab === "overview" && (
            <>
              <div className="summary-grid">
                <Card className="summary-card">
                  <div className="summary-card__top"><span>Chart of accounts</span><span className="summary-card__icon"><Icon name="finance" size={16} /></span></div>
                  <p className="summary-card__value">{accounts.length}</p>
                  <p className="summary-card__note">Server-verified account records</p>
                </Card>
                <Card className="summary-card">
                  <div className="summary-card__top"><span>Contributions</span><span className="summary-card__icon"><Icon name="user" size={16} /></span></div>
                  <p className="summary-card__value">{contributions.length}</p>
                  <p className="summary-card__note">Recorded contribution sources</p>
                </Card>
                <Card className="summary-card">
                  <div className="summary-card__top"><span>Pending approvals</span><span className="summary-card__icon"><Icon name="check" size={16} /></span></div>
                  <p className="summary-card__value">{approvals.filter((item) => item.instance_status === "pending").length}</p>
                  <p className="summary-card__note">Assigned financial decisions</p>
                </Card>
                <Card className="summary-card">
                  <div className="summary-card__top"><span>Open periods</span><span className="summary-card__icon"><Icon name="calendar" size={16} /></span></div>
                  <p className="summary-card__value">{periods.filter((item) => item.status === "open").length}</p>
                  <p className="summary-card__note">Periods available for posting</p>
                </Card>
              </div>
              <div className="dashboard-grid">
                <Card>
                  <h2>Account balances</h2>
                  {accounts.length === 0 ? (
                    <div className="table-empty"><strong>No accounts configured</strong><span>Chart-of-account setup is pending or unavailable.</span></div>
                  ) : (
                    <div className="table-scroll"><table className="data-table">
                      <thead><tr><th>Account</th><th>Currency</th><th>Server balance</th><th>Status</th></tr></thead>
                      <tbody>{accounts.map((item) => {
                        const balance = ledgerBalances.find((entry) => entry.accountId === item.id)?.balance;
                        return (
                          <tr key={item.id}>
                            <td><strong>{item.code}</strong><br />{item.name}</td>
                            <td>{item.currency}</td>
                            <td>{balance && balance !== "Unavailable" ? formatMoney(balance, item.currency) : balance ?? "Loading"}</td>
                            <td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td>
                          </tr>
                        );
                      })}</tbody>
                    </table></div>
                  )}
                </Card>
                <Card>
                  <h2>Recent transactions</h2>
                  {transactions.length === 0 ? (
                    <div className="table-empty"><strong>No transactions yet</strong><span>Posted and pending records will appear here.</span></div>
                  ) : (
                    <div className="finance-list">{transactions.slice(0, 6).map((item) => (
                      <div className="finance-list__row" key={item.id}>
                        <div><strong>{item.description}</strong><span>{formatDate(item.accounting_date)}</span></div>
                        <div className="finance-list__amount">{formatMoney(item.amount, item.currency)}<StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></div>
                      </div>
                    ))}</div>
                  )}
                </Card>
              </div>
              <Card>
                <h2>Financial periods</h2>
                {periods.length === 0 ? (
                  <div className="table-empty"><strong>No financial periods configured</strong><span>Period setup is required before postings can occur.</span></div>
                ) : (
                  <div className="table-scroll"><table className="data-table">
                    <thead><tr><th>Period</th><th>Start</th><th>End</th><th>Status</th></tr></thead>
                    <tbody>{periods.map((item) => (
                      <tr key={item.id}><td>{item.name}</td><td>{formatDate(item.period_start)}</td><td>{formatDate(item.period_end)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                    ))}</tbody>
                  </table></div>
                )}
              </Card>
            </>
          )}

          {tab === "contributions" && (
            <div className="finance-grid">
              {canContribute && (
                <Card>
                  <h2>Record contribution</h2>
                  <form className="finance-form" onSubmit={(event) => void submitContribution(event)}>
                    <label>Amount<input name="amount" pattern="[0-9]+(?:[.][0-9]{1,4})?" placeholder="1000.00" required /></label>
                    <label>Currency<input name="currency" defaultValue={selectedOrganization.currency_code} pattern="[A-Z]{3}" required /></label>
                    <label>Contribution type<input name="contribution_type" maxLength={100} required /></label>
                    <label>Accounting date<input name="accounting_date" type="date" required /></label>
                    <label>Member ID<input name="member_id" placeholder="Optional UUID" /></label>
                    <label>External reference<input name="external_reference" maxLength={200} /></label>
                    <label className="finance-form__wide">Description<textarea name="description" maxLength={2000} rows={3} /></label>
                    <div className="finance-form__actions"><Button disabled={busy} type="submit">Submit contribution</Button></div>
                  </form>
                </Card>
              )}
              {canRecordIncome && (
                <Card>
                  <h2>Record income</h2>
                  <form className="finance-form" onSubmit={(event) => void submitIncome(event)}>
                    <label>Amount<input name="amount" pattern="[0-9]+(?:[.][0-9]{1,4})?" required /></label>
                    <label>Currency<input name="currency" defaultValue={selectedOrganization.currency_code} pattern="[A-Z]{3}" required /></label>
                    <label>Source type<input name="source_type" maxLength={100} required /></label>
                    <label>Accounting date<input name="accounting_date" type="date" required /></label>
                    <label className="finance-form__wide">Description<textarea name="description" maxLength={2000} required rows={3} /></label>
                    <div className="finance-form__actions"><Button disabled={busy} type="submit">Submit income</Button></div>
                  </form>
                </Card>
              )}
              <Card>
                <h2>Expected contributions</h2>
                {obligations.length === 0 ? <div className="table-empty"><strong>No obligations recorded</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Due</th><th>Amount</th><th>Outstanding</th><th>Status</th></tr></thead><tbody>{obligations.map((item) => (
                    <tr key={item.id}><td>{formatDate(item.due_date)}</td><td>{formatMoney(item.amount, item.currency)}</td><td>{formatMoney(item.outstanding_amount, item.currency)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
              <Card>
                <h2>Contributions received</h2>
                {contributions.length === 0 ? <div className="table-empty"><strong>No contributions recorded</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Type</th><th>Date</th><th>Amount</th><th>Status</th></tr></thead><tbody>{contributions.map((item) => (
                    <tr key={item.id}><td>{item.contribution_type}</td><td>{formatDate(item.accounting_date)}</td><td>{formatMoney(item.amount, item.currency)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
              <Card>
                <h2>Other income</h2>
                {income.length === 0 ? <div className="table-empty"><strong>No income recorded</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Source</th><th>Date</th><th>Amount</th><th>Status</th></tr></thead><tbody>{income.map((item) => (
                    <tr key={item.id}><td>{item.source_type}</td><td>{formatDate(item.accounting_date)}</td><td>{formatMoney(item.amount, item.currency)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
            </div>
          )}

          {tab === "payments" && (
            <div className="finance-grid">
              {canRequestPayment && (
                <Card>
                  <h2>Create payment request</h2>
                  <form className="finance-form" onSubmit={(event) => void submitPayment(event)}>
                    <label>Amount<input name="amount" pattern="[0-9]+(?:[.][0-9]{1,4})?" required /></label>
                    <label>Currency<input name="currency" defaultValue={selectedOrganization.currency_code} pattern="[A-Z]{3}" required /></label>
                    <label>Request date<input name="request_date" type="date" required /></label>
                    <label className="finance-form__wide">Purpose<textarea name="purpose" maxLength={2000} required rows={3} /></label>
                    <div className="finance-form__actions"><Button disabled={busy} type="submit">Create draft</Button></div>
                  </form>
                </Card>
              )}
              {canRecordExpense && (
                <Card>
                  <h2>Record expense</h2>
                  <form className="finance-form" onSubmit={(event) => void submitExpense(event)}>
                    <label>Amount<input name="amount" pattern="[0-9]+(?:[.][0-9]{1,4})?" required /></label>
                    <label>Currency<input name="currency" defaultValue={selectedOrganization.currency_code} pattern="[A-Z]{3}" required /></label>
                    <label>Expense type<input name="expense_type" maxLength={100} required /></label>
                    <label>Accounting date<input name="accounting_date" type="date" required /></label>
                    <label className="finance-form__wide">Description<textarea name="description" maxLength={2000} required rows={3} /></label>
                    <div className="finance-form__actions"><Button disabled={busy} type="submit">Submit expense</Button></div>
                  </form>
                </Card>
              )}
              <Card>
                <h2>Payment requests</h2>
                {payments.length === 0 ? <div className="table-empty"><strong>No payment requests</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Purpose</th><th>Date</th><th>Amount</th><th>Status</th></tr></thead><tbody>{payments.map((item) => (
                    <tr key={item.id}><td>{item.purpose}</td><td>{formatDate(item.request_date)}</td><td>{formatMoney(item.amount, item.currency)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
              <Card>
                <h2>Approval queue</h2>
                {approvals.length === 0 ? <div className="table-empty"><strong>No assigned approvals</strong></div> : (
                  <div className="finance-list">{approvals.map((item) => (
                    <div className="finance-list__row" key={item.id}>
                      <div><strong>{item.purpose}</strong><span>{formatMoney(item.amount, item.currency)}</span></div>
                      {permissions.has("approvals:decide") && item.assignment_status === "pending" ? (
                        <div className="finance-actions">
                          <Button disabled={busy} onClick={() => void submitApproval(item.id, "approved")} type="button">Approve</Button>
                          <Button disabled={busy} onClick={() => void submitApproval(item.id, "rejected")} type="button" variant="danger">Reject</Button>
                        </div>
                      ) : <StatusBadge tone={statusTone(item.instance_status)}>{item.instance_status}</StatusBadge>}
                    </div>
                  ))}</div>
                )}
              </Card>
              <Card>
                <h2>Payment executions</h2>
                {executions.length === 0 ? <div className="table-empty"><strong>No executions recorded</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Reference</th><th>Method</th><th>Date</th><th>Amount</th><th>Status</th></tr></thead><tbody>{executions.map((item) => (
                    <tr key={item.id}><td>{item.reference}</td><td>{item.payment_method}</td><td>{formatDate(item.executed_at)}</td><td>{formatMoney(item.amount, item.currency)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
              <Card>
                <h2>Expenses</h2>
                {expenses.length === 0 ? <div className="table-empty"><strong>No expenses recorded</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Type</th><th>Date</th><th>Amount</th><th>Status</th></tr></thead><tbody>{expenses.map((item) => (
                    <tr key={item.id}><td>{item.expense_type}</td><td>{formatDate(item.accounting_date)}</td><td>{formatMoney(item.amount, item.currency)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
            </div>
          )}

          {tab === "accounting" && (
            <div className="finance-grid">
              <Card>
                <h2>Chart of accounts</h2>
                {accounts.length === 0 ? <div className="table-empty"><strong>No accounts configured</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Code</th><th>Name</th><th>Currency</th><th>Status</th></tr></thead><tbody>{accounts.map((item) => (
                    <tr key={item.id}><td>{item.code}</td><td>{item.name}</td><td>{item.currency}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
              <Card>
                <h2>Trial balance</h2>
                {trialRows.length === 0 ? <div className="table-empty"><strong>No trial balance available</strong><span>Configure and post accounting activity first.</span></div> : (
                  <>
                    <div className="table-scroll"><table className="data-table"><thead><tr><th>Account</th><th>Classification</th><th>Debit</th><th>Credit</th></tr></thead><tbody>{trialRows.map((item) => (
                      <tr key={item.account_id}><td><strong>{item.code}</strong> {item.name}</td><td>{item.classification}</td><td>{item.debit}</td><td>{item.credit}</td></tr>
                    ))}</tbody></table></div>
                    {trialTotal && <p className="finance-note">Server totals: debit {trialTotal.debit} · credit {trialTotal.credit} · {trialTotal.balanced ? "balanced" : "not balanced"}</p>}
                  </>
                )}
              </Card>
              <Card>
                <h2>Recent journal transactions</h2>
                {transactions.length === 0 ? <div className="table-empty"><strong>No journal-linked transactions</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Date</th><th>Description</th><th>Amount</th><th>Status</th></tr></thead><tbody>{transactions.map((item) => (
                    <tr key={item.id}><td>{formatDate(item.accounting_date)}</td><td>{item.description}</td><td>{formatMoney(item.amount, item.currency)}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
            </div>
          )}

          {tab === "reconciliation" && (
            <div className="finance-grid">
              {canReconcile && (
                <Card>
                  <h2>Start reconciliation</h2>
                  <form className="finance-form" onSubmit={(event) => void submitReconciliation(event)}>
                    <label>Account<select name="account_id" required><option value="">Select account</option>{accounts.map((item) => <option key={item.id} value={item.id}>{item.code} — {item.name}</option>)}</select></label>
                    <label>Period<select name="period_id" required><option value="">Select period</option>{periods.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
                    <label>Statement balance<input name="statement_balance" required /></label>
                    <div className="finance-form__actions"><Button disabled={busy} type="submit">Create reconciliation</Button></div>
                  </form>
                </Card>
              )}
              {canReverse && (
                <Card>
                  <h2>Reverse posted transaction</h2>
                  <form className="finance-form" onSubmit={(event) => void submitReversal(event)}>
                    <label>Transaction UUID<input name="transaction_id" required /></label>
                    <label>Effective date<input name="effective_date" type="date" required /></label>
                    <label className="finance-form__wide">Reason<textarea name="reason" maxLength={4000} required rows={3} /></label>
                    <div className="finance-form__actions"><Button disabled={busy} type="submit" variant="danger">Create reversal</Button></div>
                  </form>
                </Card>
              )}
              <Card>
                <h2>Reconciliation records</h2>
                {reconciliations.length === 0 ? <div className="table-empty"><strong>No reconciliations</strong></div> : (
                  <div className="table-scroll"><table className="data-table"><thead><tr><th>Statement balance</th><th>Book balance</th><th>Difference</th><th>Status</th></tr></thead><tbody>{reconciliations.map((item) => (
                    <tr key={item.id}><td>{item.statement_balance}</td><td>{item.book_balance}</td><td>{item.difference}</td><td><StatusBadge tone={statusTone(item.status)}>{item.status}</StatusBadge></td></tr>
                  ))}</tbody></table></div>
                )}
              </Card>
              {!canReconcile && !canReverse && (
                <Card><Feedback kind="info">Reconciliation and reversal operations require approved finance permissions and remain unavailable.</Feedback></Card>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
