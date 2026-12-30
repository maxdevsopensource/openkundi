# OpenKundi CBO Financial Management Architecture

**Status:** Block 21 backend foundation and Block 22 frontend integration implemented. Proposed finance permissions remain inactive pending owner approval.

**Scope:** CBO financial accountability on OpenKundi's shared organization platform. Block 21 implements the conservative backend foundation and Block 22 adds a permission-gated frontend without activating proposed finance permissions.

**Related specifications:**

- [Project design](../PROJECT_DESIGN.md)
- [Database design](./DATABASE_DESIGN.md)
- [API architecture](./API_ARCHITECTURE.md)
- [OpenAPI contract](./openapi.yaml)
- [Authorization](./AUTHORIZATION.md)
- [CBO governance policies](./CBO_GOVERNANCE_POLICIES.md)
- [CBO governance technical architecture](./CBO_GOVERNANCE_TECHNICAL_ARCHITECTURE.md)

## 1. Product scope and non-goals

### 1.1 Product goals

The finance workspace should help a CBO:

- Establish a controlled chart of accounts, financial year/periods and opening position.
- Record contributions, donations, grants and other organizational income.
- Track expected member contributions separately from receipts.
- Record spending requests, approvals, execution evidence, expenses and corrections.
- Generate double-entry accounting records from validated business operations.
- See account ledger history and produce understandable financial statements.
- Reconcile financial records against external statements and supporting evidence.
- Present traceable, permission-scoped financial summaries to authorized governance bodies.
- Retain complete financial and approval history for authorized review.

The interface is an organizational recordkeeping and accountability tool. It must not represent that money is held, transferred, cleared or verified by OpenKundi unless the corresponding external evidence and verification workflow actually support that status.

### 1.2 Non-goals

OpenKundi is not:

- A bank, SACCO core banking platform, payment processor or wallet.
- An automatic payment-execution service.
- A general-purpose ERP or payroll system.
- A donor relationship-management or grant-management suite.
- A lending, interest calculation, investment or portfolio platform.
- A replacement for professional accounting, tax or legal advice.

External payment rails, bank connectivity and provider integrations are optional future projects with separate security, reconciliation, operational and product approval. The first implementation records externally executed events and references; it does not initiate transfers.

### 1.3 Product principles

1. Reuse the current accounting ledger and transaction foundations; do not create a second ledger.
2. Keep operational source records, approvals, payment execution and accounting postings linked but distinct.
3. Generate journal postings on the server from validated business operations.
4. Require debits and credits to balance for every posted entry.
5. Treat posted records as immutable; correct by reversal or approved adjustment.
6. Never allow a role title, governance position, client-side value or organization ID to grant financial authority.
7. Preserve per-organization tenant isolation and audit history.
8. Configure organization rules from approved policy; do not hardcode universal payment limits or legal requirements.
9. Prefer a small, explainable CBO accounting scope over specialist ERP behavior.

## 2. Existing architecture and implementation status

The financial entities below exist as SQLAlchemy metadata and in the initial schema migration. They are **foundational schema only**: the active FastAPI application currently registers no finance, contribution, approval, report or reconciliation routers/services.

`docs/API_ARCHITECTURE.md` and `docs/openapi.yaml` contain design-time finance and approval operations, not live API support. Their paths and schemas are not evidence that an endpoint is implemented.

The initial migration supplies organization RLS policies for tenant tables discovered from SQLAlchemy metadata. It also creates triggers that prevent update/delete of records already in `posted` state for `journal_entries`, `financial_transactions`, and `payment_executions`, plus posted `journal_lines`. These are a useful foundation but do not yet establish all accounting rules or protect every finance source/history table.

### 2.1 Existing table reuse assessment

| Existing table/model | Reuse for | Current facts and limitations | Design treatment |
|---|---|---|---|
| `organizations` | Tenant root and organization currency | Existing organization includes `currency_code`; no finance workflow is attached | Reuse; use the approved organization currency as the proposed functional currency for initial implementation, pending currency policy approval |
| `organization_settings` | Organization-level setting storage | Key/value settings exist; no finance setting schema or versioned effective policy | Reuse only for non-sensitive preferences if a typed contract is approved; do not store balances, posting rules or policy history as unvalidated arbitrary JSON |
| `financial_account_classifications` | Stable account classifications and normal balance | Global classification table with `code`, `name`, debit/credit `normal_balance`; global unique code | Reuse as controlled classification metadata; changes are migration/administrative, not organization configuration |
| `financial_accounts` | Organization chart of accounts | Organization, code, name, classification, nullable `parent_id`, currency, status; has unique org/code and org/id | Reuse. `parent_id` currently has no FK or same-tenant constraint; no opening/effective date, contra/closing metadata or restriction fields |
| `financial_periods` | Organization accounting periods | Date range, name, status; check end >= start and exact-range uniqueness | Reuse. No non-overlap constraint, basis, closed/locked actor, close snapshot, or reopening history |
| `financial_transactions` | Common transaction/source aggregate | Date, amount `NUMERIC(20,4)`, currency, description, optional `project_id`, status and `posted_at` | Reuse as the accounting source record; define source-type/reference and idempotency semantics. The optional project reference currently has no FK in the inspected model |
| `transaction_journal_links` | Link one transaction to one or more entries | Organization-scoped composite FKs; append-oriented unique tuple | Reuse. Add idempotency/uniqueness rules so one source operation cannot post twice accidentally |
| `journal_entries` | General ledger posting header | Organization, nullable `period_id`, accounting date, posted timestamp, description and status | Reuse. `period_id` currently lacks an org-composite FK; header lacks source type/reference, reversal linkage, functional currency, actor and approval-policy snapshot |
| `journal_lines` | Debit/credit entries | Organization, entry/account composite FKs; `NUMERIC(20,4)`; nonnegative and one-sided checks | Reuse. Existing checks do not prove entry balance, minimum line count, currency consistency or locked-period restrictions |
| `income_records` | Income source detail | Organization, nullable transaction id, amount, currency, source type, accounting date, status | Reuse, but transaction link is not currently a composite FK; no member/grant/donor/source-reference or receipt link |
| `expense_records` | Expense classification/detail | Organization, nullable transaction id, amount, currency, expense type, accounting date, status | Reuse, but transaction link is not currently a composite FK; no request/execution/source-document relation or immutable posting history |
| `contribution_records` | Member- or organization-level contributions | Model is in `members.py`; nullable member, amount, currency, type, `accounting_date`, status, description | Reuse, not duplicate. Migration uses `NUMERIC(20,4)`, but the Python annotation is `float`; model says `datetime` while migration column is naive `DateTime`. This must be reconciled to `Decimal` and date/timestamp semantics before implementation. Missing same-tenant member FK, transaction link, expected/received distinction, verification actor and receipt reference |
| `payment_requests` | Request, authorization and lifecycle | Organization, amount, currency, purpose, date, optional project, requester, status | Reuse. Current request has a single amount; request lines exist. Approval instance linkage, submit/decision history, immutable approved snapshot and payee details are not defined at this table |
| `payment_request_lines` | Purpose/allocation breakdown | Tenant-composite parent FK, description and amount | Reuse; lines are mutable only before approval/posting. No account/budget allocation reference or currency field |
| `payment_executions` | Record an externally executed payment | Request, execution timestamp, method, reference, executor and status; tenant parent FK | Reuse. It records evidence, not actual transfer; no allocation/partial-payment semantics or execution currency; existing immutable trigger applies when status is posted |
| `financial_adjustments` | Requested corrections | Transaction, reason, effective date, status, creator | Reuse as adjustment workflow anchor. No adjustment lines, approver, posting entry link or decision-history relation |
| `financial_reversals` | Reversal request/record | Transaction, reason, date, nullable reversing entry, status, creator | Reuse. Reversing entry currently lacks a composite FK; no unique one-full-reversal constraint or partial-reversal allocation rules |
| `financial_documents` | Attach document references to financial transaction | Organization, nullable transaction, document ID, relation type | Reuse. Current model has no declared FK to `documents` or composite transaction FK; authorize the document independently before attaching |
| `account_reconciliations` | Account/period reconciliation header and summary | Account, period, statement/reconciled balances, status, reconciled timestamp; unique org/account/period | Reuse. Account and period fields currently lack composite FKs; no individual statement lines, match state, reviewer or correction history |
| `approval_policies` / `approval_policy_versions` | Versioned organization approval configuration | Policy header and versioned JSON rules | Reuse. Validate policy JSON against a versioned server schema; approval version should be immutable once used |
| `approval_instances` / `approval_steps` / `approval_assignments` / `approval_decisions` | Per-request approval state and immutable decisions | Existing workflow records support sequential/parallel stage concept and decision reason/actor | Reuse. Several current relationships are missing FKs/composite tenant constraints; bind each instance to a request in a typed, tenant-safe way and persist the policy version snapshot |
| `documents`, `document_versions`, access events | Private receipts, invoices, vouchers, statement evidence | Existing private document/version model and access event foundation | Reuse for binary records; finance link rows contain references only. Apply document authorization on every read/download |
| `audit_events`, `audit_event_changes` | Organization-scoped immutable operational audit | Existing append-oriented event and field-change entities | Reuse. Do not write full bank/account numbers, personal credentials, unnecessary donor/member data, or sensitive document contents to audit metadata |
| `notifications`, `notification_deliveries`, `notification_preferences` | In-app notices and delivery outcomes | Reusable existing notification foundation | Reuse; notify assigned approvers/requesters on important state transitions without putting sensitive financial amounts or attachment contents in previews |
| `projects` / budgets | Optional project tagging and budget control | Project entities are foundational; no verified operational budget approval integration | Reuse tenant-scoped project references only after validating relation constraints. Budget enforcement is a separate approved scope; never imply budget control exists when it does not |

### 2.2 Existing schema and contract gaps that must be resolved

Before finance implementation, database/API review should address:

1. `ContributionRecord.amount` should be represented as Python `Decimal`, not `float`. Its database `accounting_date` is currently `DateTime()` without timezone although the model type and financial date usage are inconsistent. Choose a calendar date for accounting recognition and a separate timezone-aware timestamp for receipt/verification events.
2. Add composite organization-scoped FKs for parent relations that currently only store IDs: account parent, journal period, income/expense/contribution transaction, contribution member, document-to-finance transaction/document, reconciliation account/period, approval policy and approval hierarchy, reversal entry, and any project reference.
3. Add database-level cross-row journal validation, period locking, and complete posted-source protections; row-level `CHECK` constraints alone cannot compare sums across journal lines.
4. Establish whether the business source record or `financial_transactions` is the canonical posted transaction representation. Recommendation: retain business-specific source records and a single canonical transaction link to generated ledger entries, not parallel independent balances.
5. The OpenAPI `JournalEntryCreateRequest` currently includes caller-supplied lines while architecture says postings are generated by backend business logic. Resolve this mismatch: ordinary operations must not submit arbitrary journal lines; any restricted manual journal adjustment requires explicit permission, approval, reason, and server-side balancing.
6. Existing `status='reversed'` wording conflicts with triggers that prohibit any update when a record is already `posted`. Preserve the posted original unchanged and represent reversals as linked records/entries; derive a reversed presentation state from linked reversals, or approve and narrowly implement a separate immutable status-event model.
7. `account_reconciliations.reconciled_balance` needs an unambiguous definition. It should be a computed ledger balance at the reconciliation cut-off, not a balance supplied as authoritative by the client.
8. Current finance API contracts use proposed permission identifiers, while the active permission catalogue contains no finance permissions and no finance routes are mounted.

## 3. Financial setup and accounting model

### 3.1 Financial settings

The organization must have an approved financial configuration before posting:

- Functional currency (initial recommendation: `organizations.currency_code`).
- Accounting basis: `cash` or `accrual`, explicitly selected.
- Effective date of accounting basis and configuration version.
- Period calendar and posting cut-off policy.
- Receipt identifier format and sequence scope, after owner approval.
- Approval policy references and any approved transaction limits.
- Opening-balance effective date and independent review evidence.

Proposed missing entity: `organization_finance_settings` (one organization-owned record, versioned effective changes). Fields should include organization ID, functional currency, accounting basis, effective date, active policy/version references, and actor/audit references. Configuration changes after financial postings must be versioned and must not reinterpret prior reports silently.

Do not treat arbitrary settings JSON as the only source of critical accounting configuration. Do not assume a Kenyan fiscal year, statutory report layout, filing deadline or accounting treatment without validation.

### 3.2 Chart of accounts

Use `financial_accounts` and global `financial_account_classifications`; do not create a second account catalogue. Provide a reviewed starter chart as optional templates, not as compulsory legal/accounting advice. Account classification controls normal balance and report grouping; organization accounts hold the actual codes and names.

Proposed account constraints/metadata:

- Same-organization parent/child relation; prevent self-parent and hierarchy cycles.
- Unique organization-local code; preserve codes once referenced by posted lines.
- Classification from the approved stable classification catalogue.
- Status lifecycle: `active` → `archived`; an account with history cannot be deleted.
- Account currency/functional currency compatibility.
- Effective-date and report-section metadata only if the final report model requires it.
- Restricted/system control accounts cannot be disabled while referenced by active policy or unclosed balances.

### 3.3 Financial periods

Reuse `financial_periods`; proposed lifecycle:

```mermaid
stateDiagram-v2
    [*] --> Open: Create approved calendar period
    Open --> Closing: Authorized close request
    Closing --> Open: Validation fails or close rejected
    Closing --> Closed: Reconciliation and reports reviewed
    Closed --> Locked: Final lock decision
    Closed --> Open: Controlled reopen with reason and approval
    Locked --> Locked: No ordinary reopen
```

Posting requires an open period and a valid accounting date. Closed or locked periods reject ordinary source postings, approvals and back-dated adjustments. Reopening must be a distinct audited action, require a reason and appropriate independent approval, and preserve the original close/reopen history. Period overlap rules, calendar, reopen authority and whether locked periods can ever be reopened remain pending.

### 3.4 Opening balances

Do not store editable account balances on `financial_accounts`. Opening balances are a one-time, dated and reviewed journal opening entry, balanced to an explicitly approved opening equity/fund-balance account. It should:

- Be generated only by a backend setup service.
- Record the as-of date, source evidence, preparer and independent reviewer.
- Require all configured accounts and currencies to balance.
- Be idempotent and impossible to silently replace once posted.
- Use a reversing/adjusting entry for later correction.

Whether to support importing opening balances at first release, and the approval authority/evidence required, are pending decisions.

### 3.5 Accounting basis and postings

The project design approves both cash and accrual approaches, but recognition policy is not yet finalized. Configure the organization's basis and its effective date; do not infer it from payment method. CBO-specific recognition for grants, restricted funds, pledges, in-kind contributions, prepayments, fixed assets and other special cases needs accounting review.

Standard double-entry examples are explanatory only and must be applied through reviewed backend posting rules:

| Business event | Illustrative debit | Illustrative credit |
|---|---|---|
| Cash contribution received | Cash/bank asset | Contribution income or approved fund classification |
| Donation received with restriction | Cash/bank asset | Restricted fund/liability or income treatment set by policy |
| Expense paid immediately | Expense account | Cash/bank asset |
| Expense approved but unpaid (accrual basis if applicable) | Expense/prepayment/asset as policy determines | Payable |
| Payable settled | Payable | Cash/bank asset |
| Grant cash received before conditions/recognition | Cash/bank asset | Deferred grant balance where applicable |

The client sends a business operation, amount, currency, effective/accounting date, classification and evidence references. The backend derives the journal accounts and lines from active server policy and validates the result. Amounts, debits/credits, computed balances, account IDs for controlled accounts and report totals are never trusted from the client.

### 3.6 Currency and precision

Use `Decimal` in Python and decimal strings at API boundaries. Existing ledger columns use `NUMERIC(20,4)`; retain this database precision unless a reviewed migration changes it. Four decimal places do not mean every currency may be posted to four fractional units. Validate currency and allowed scale at service boundaries and round only under an explicitly approved currency policy.

Recommended phase-one policy: each journal entry balances in the organization's single functional currency. Because current account rows include `currency` but journal lines do not, multi-currency posting must remain disabled until a reviewed design adds transaction/functional currency amounts, exchange-rate source/time, rounding rules, realized/unrealized differences, and report translation policy. Do not silently convert or round foreign-currency amounts.

## 4. Core entities and relationships

All tenant-owned records use UUID IDs, mandatory `organization_id`, `(organization_id,id)` keys as needed for composite references, UTC timestamps for instants, date-only accounting/effective dates, RLS, and immutable history after posting. Exact field types are subject to schema review before migrations.

### 4.1 Existing entities to retain

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ FINANCIAL_ACCOUNTS : owns
    FINANCIAL_ACCOUNT_CLASSIFICATIONS ||--o{ FINANCIAL_ACCOUNTS : classifies
    FINANCIAL_ACCOUNTS ||--o{ JOURNAL_LINES : receives
    JOURNAL_ENTRIES ||--|{ JOURNAL_LINES : contains
    FINANCIAL_PERIODS ||--o{ JOURNAL_ENTRIES : covers
    FINANCIAL_TRANSACTIONS ||--o{ TRANSACTION_JOURNAL_LINKS : source
    JOURNAL_ENTRIES ||--o{ TRANSACTION_JOURNAL_LINKS : posts
    FINANCIAL_TRANSACTIONS ||--o| INCOME_RECORDS : detail
    FINANCIAL_TRANSACTIONS ||--o| EXPENSE_RECORDS : detail
    FINANCIAL_TRANSACTIONS ||--o| CONTRIBUTION_RECORDS : detail
    MEMBERS ||--o{ CONTRIBUTION_RECORDS : contributes
    PAYMENT_REQUESTS ||--o{ PAYMENT_REQUEST_LINES : itemizes
    PAYMENT_REQUESTS ||--o{ PAYMENT_EXECUTIONS : executed_as
    PAYMENT_REQUESTS ||--o| APPROVAL_INSTANCES : requires
    APPROVAL_INSTANCES ||--|{ APPROVAL_STEPS : contains
    APPROVAL_STEPS ||--|{ APPROVAL_ASSIGNMENTS : assigns
    APPROVAL_ASSIGNMENTS ||--o{ APPROVAL_DECISIONS : records
    FINANCIAL_TRANSACTIONS ||--o{ FINANCIAL_DOCUMENTS : evidence
    DOCUMENTS ||--o{ FINANCIAL_DOCUMENTS : referenced
    FINANCIAL_ACCOUNTS ||--o{ ACCOUNT_RECONCILIATIONS : reconciled
    FINANCIAL_PERIODS ||--o{ ACCOUNT_RECONCILIATIONS : period
```

The diagram expresses intended relationships; the mapping above identifies where current constraints do not yet enforce them.

### 4.2 Missing or incomplete entities

| Proposed entity | Purpose and key relationships | State/constraints |
|---|---|---|
| `organization_finance_settings` and `finance_setting_versions` | Effective-dated currency, accounting basis, close policy, receipt setup; belongs to organization | One effective active version; append history; no retroactive interpretation |
| `contribution_obligations` (or approved equivalent) | Expected member contribution/dues amount, period/due date, policy/source and member; distinct from receipt | Proposed → due/partially satisfied/satisfied/waived/cancelled; cannot fabricate receipt or income. Whether recurring obligations are in first release is pending |
| `contribution_allocations` | Apply one received contribution to one or more expected obligations, with amount and currency | Tenant-composite references; allocations cannot exceed verified receipt or obligation; corrections appended |
| `receipt_records` | Receipt number, issued time, issuer, contribution/income source, recipient display reference, amount/currency, status, reissue/supersession | Sequence uniqueness by approved organization/period scope; voids/reprints are append-only events; avoid storing unnecessary personal data |
| `financial_source_verifications` (or typed verification history) | Independent verification of income/contribution/payment evidence; actor, time, decision, reason, evidence | No requester self-verification; immutable decisions; supports the approved direct-vs-verification policy |
| `approval_request_links` / typed request FK | Connect an approval instance to a tenant-scoped payment/adjustment/configuration request | Prefer explicit nullable typed composite FKs or subtype tables over arbitrary `request_type`/`request_id` without relational enforcement |
| `approval_policy_version` relations and assignment snapshots | Bind each approval instance and decision to exact immutable rules, approval authority/thresholds and assigned actors | Snapshotted on submission; later policy edits do not change in-flight approvals |
| `journal_entry_source` or typed posting metadata | Idempotent source type/ID, posting rule version, actor/service, and reversal relationships for generated entry | Unique org/source/operation to prevent duplicate posting; generated, not client-authorized account mappings |
| `journal_entry_lines` protection/validation mechanisms | Deferred balance validator, minimum-line validator, currency and period checks, duplicate posting guard | Trigger/constraint/service combination; database invariant remains final defense |
| `adjustment_lines` / source relation | Proposed debit/credit adjustment detail and original source; linked approval and resulting journal entry | Approved, posted, rejected, reversed; client-provided details validated and balanced server-side; never edit posted entry |
| `reconciliation_items` | Statement evidence/import row, reference/date/amount, linked ledger transaction, match/unmatch history | Imported evidence must be immutable; matching is a recorded relation; unmatched and duplicate candidates remain visible |
| `reconciliation_history` / review record | Prepared by, reviewed by, statement cut-off, computed ledger balance, variance, final decision and correction references | Cannot reconcile when unexplained difference violates configured policy; correction creates another event |
| `financial_activity_events` (only if audit_events is insufficient) | Domain-level field history/reportable transaction event stream | Prefer existing `audit_events` and `audit_event_changes`; add only when required audit semantics cannot be supported there |
| `finance_report_runs` (only if export_jobs is insufficient) | Reproducible report run inputs, basis/config version, timestamp and output reference | Reuse shared `export_jobs`/`export_files` if they can retain these immutable report parameters |

Do not create all proposed tables automatically. Review each against the present models, document store, audit infrastructure and actual CBO workflow before model/migration work.

## 5. Financial workflows

### 5.1 Recording and confirming member contributions

**Actors:** finance recorder; contributor/member; independent verifier when configured; authorized receipt issuer. A contributor may be an unlinked CBO member; login membership is not required for a member record.

1. If contribution schedules are approved, create or view an expected obligation. Expectations remain separate from receipts and accounting entries.
2. Record a received contribution with member (optional if organization-level), contribution type, amount/currency, receipt/accounting date, method/reference, and private supporting evidence.
3. Initial state is `pending_verification` or `recorded` according to the active organization policy. The UI clearly distinguishes entered from verified.
4. When independent verification is required, an eligible verifier reviews evidence and confirms or rejects with reason. The recorder cannot verify their own item.
5. A verified/directly recorded receipt is posted by the backend to a journal entry in an open period. The source record, generated posting and transaction-journal link commit atomically.
6. Allocate the receipt to one or more obligations if supported; display outstanding expected amounts without describing them as cash or recognized revenue.
7. Generate a receipt only after the required recorded/verified status. A receipt is an evidence document/reference; it is not proof of bank settlement beyond the captured verification.
8. Corrections use an audited correction/reversal workflow and preserve original receipt number/history.

**Failure/validation:** invalid member scope, inactive member (policy-dependent), negative/zero amount, currency mismatch, duplicate external reference, closed period, missing evidence where required, verifier conflict, duplicate idempotency key with changed payload, or inability to produce a balanced journal must fail without partial posting.

### 5.2 Recording other income

Donations, grants, fundraising, project funding and other income use `income_records` plus the common financial transaction and journal link. The server validates source classification, accounting basis, date, organization currency, restricted-fund treatment when configured, evidence, and approval/verification policy. The platform does not add donor CRM records or infer grant conditions. For grant conditions/restrictions outside the approved source data, capture a limited source/reference and attach private documents.

### 5.3 Requesting, approving and paying expenditure

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> PendingApproval: Submit validated request
    PendingApproval --> Rejected: Required approver rejects with reason
    PendingApproval --> Approved: Required independent approvals complete
    PendingApproval --> Cancelled: Authorized cancellation
    Approved --> ExecutedPartially: Record permitted partial execution
    Approved --> Executed: Record full external payment
    ExecutedPartially --> Executed: Complete remaining approved amount
    Executed --> Posted: Backend creates expense/payment journal posting
    Posted --> ReversedByNewEntry: Approved reversal or adjustment
    Rejected --> Draft: Resubmit as new/revised version if policy permits
    Cancelled --> [*]
```

1. Requester creates a draft with purpose, payee description, amount/currency, requested date, optional project, allocations and supporting documents.
2. On submission, the server validates policy/version, approval threshold, available approved authority, budget treatment if enabled, and completeness. It freezes a request version and creates an `approval_instance`.
3. Approval decisions are taken by assigned eligible approvers. The requester cannot approve their own request. Approver delegation, conflicts, quorum or parallel stage semantics come from the approved version, not client payload.
4. Any material change before execution invalidates completed approvals and requires a new version/reapproval; no pending request should mutate under an existing approval snapshot.
5. Approval means authority to execute only; it is not evidence that payment occurred.
6. An authorized executor separately records payment time, payment method and external reference, amount (including partial amounts only if explicitly supported), and evidence. The executor should be distinct from the requester/approver when configured or required.
7. The backend creates expense/payment transaction and balanced journal posting using active mapping policy; record `payment_execution`, transaction, journal entry and audit event atomically.
8. Duplicate payment reference or idempotency request is rejected or returned as the same result under approved uniqueness rules.
9. Corrections after posting use an approved reversal/adjustment; never edit or delete the original.

Approval limits, eligible governance authority, partial payments, cancellation after approval, executor separation and budget enforcement require policy approval.

### 5.4 Posting and reversal

```mermaid
sequenceDiagram
    actor U as Authorized user/service
    participant API as Finance service
    participant DB as PostgreSQL
    U->>API: Submit business operation + Idempotency-Key
    API->>DB: Begin tenant transaction; lock source and period
    API->>API: Validate state, policy version, basis, currency, permissions
    API->>API: Derive posting from server rules
    API->>API: Verify positive lines and debit total = credit total
    API->>DB: Insert source, transaction, journal, lines, link, audit, outbox
    DB->>DB: Enforce tenant FK, RLS, period, uniqueness, deferred balance checks
    DB-->>API: Commit atomically
    API-->>U: Return posted source and journal reference
```

On failure, the entire business operation, journal, audit and outbox work must roll back. Background notifications may be dispatched from an outbox after commit; a failed notification must not undo the financial posting.

Reversal workflow:

1. Authorized user requests reversal with reason, proposed accounting date, evidence and idempotency key.
2. Service locks original source and its journal link; ensures it is posted, tenant-scoped, not already fully reversed, and reversal date lies in an open period.
3. Independent approval is required according to policy; a reversal requester cannot approve their own reversal when segregation applies.
4. Service creates a new reversal source/event and new journal entry with exact opposite lines (or policy-approved partial allocation). Currency and original account treatment are preserved.
5. Original posted source, entry and lines remain unchanged. Mark a derived reversal relationship; do not update a posted row to change status if the immutable trigger prohibits it.
6. Link, approval, reason, actor, date, original and reversal references are auditable and reportable.

### 5.5 External reconciliation

Reconciliation compares ledger activity with an external cash/bank statement or other approved evidence. It does not connect to a bank automatically.

1. Select tenant account and statement period; upload or reference evidence through private document storage.
2. Record statement opening/closing balances and transaction lines from controlled import or manual review. Imported source lines retain original values and checksum/reference; they are not editable evidence.
3. Match each statement item to one or more posted ledger transactions under currency, date and amount tolerances approved by policy.
4. List unmatched statement and ledger items, duplicates and variances; a user cannot force a reconciled status by supplying a matching final balance.
5. An independent reviewer approves a complete reconciliation when required; store computed ledger closing balance, statement balance, variance and evidence.
6. Corrections to a matched posted transaction are new ledger entries; then reconciliation is reopened/reperformed with a new audit event rather than overwritten.

Detailed line matching, import format, material variance tolerances and whether bank statement files can be processed automatically remain pending.

### 5.6 Period close and governance reporting

Period close is a controlled workflow:

1. Confirm all required income, expenses, contributions and payment executions are either posted or explicitly carried forward/voided with reasons.
2. Confirm required account reconciliations; identify pending approvals, unmatched transactions and incomplete evidence.
3. Run trial balance and configured statements using one accounting basis and a fixed as-of/cut-off date.
4. Reviewer checks report totals and source exceptions; approval and close evidence are recorded.
5. Close the period atomically only if policy validation passes; save report run parameters/configuration version and close audit event.
6. Lock period or permit controlled reopening only under approved policy.
7. Meeting summary exposes only approved aggregate data and source date/basis. Member-level statements and sensitive supporting records are not automatically included.

Whether income/expense accounts are closed to accumulated funds, which closing journal is generated, and when statutory/internal reporting periods close require accountant/domain review. Do not call a trial balance or report legally compliant by default.

## 6. Status transitions

| Record | Proposed state path | Rules |
|---|---|---|
| Contribution receipt | `draft` → `pending_verification` → `verified`/`rejected`; or `recorded`; then derived `posted` → reversal event | Direct verification vs independent review configured. Posted ledger link is immutable; correction is a new event |
| Expected contribution obligation | `scheduled` → `due` → `partially_satisfied` → `satisfied`; or `waived`/`cancelled` | Not a financial receipt; posting occurs only on actual qualifying receipt |
| Income/expense source | `draft` → `pending_approval` or `pending_verification` → `approved`/`verified` → `posted`; rejected/cancelled alternatives | Server validates account mapping and period; immutable once posted |
| Payment request | `draft` → `pending_approval` → `approved`/`rejected`/`cancelled` → `executed` → `posted` | Approval != payment. Material amendment after submission requires a new version/reapproval |
| Approval instance | `pending` → `approved`/`rejected`/`cancelled` | Policy version and assignments frozen at submission; decisions append-only |
| Journal entry | `draft` → `posted`; posted effect may be `reversed_by` a new posted entry | Do not edit/delete posted entry or lines; reject empty/unbalanced entries |
| Adjustment/reversal | `draft` → `pending_approval` → `approved` → `posted`; or `rejected`/`cancelled` | New journal entry; exact original remains; reason and approval mandatory |
| Reconciliation | `draft` → `in_progress` → `review` → `reconciled`; reopen/reperform as separate history | Persist statement evidence, computed ledger balance, variance and reviewer |
| Financial period | `open` → `closing` → `closed` → `locked`; controlled reopen from `closed` only | Block posting when not open; reopening creates new audit history |

Final enum strings and exact transitions are API/database contract decisions, not active implementation facts.

## 7. Approval, authority and proposed permissions

### 7.1 Separation of authority

Keep these independent:

- **Administrative RBAC:** backend permission to create/read/submit/approve/execute within a domain.
- **Financial approval authority:** transaction-specific assignment derived from an active, versioned approval policy and assigned approver.
- **Governance authority:** approved body decision/resolution or authorized governance assignment under the organization's rules.
- **Audit access:** separately controlled `audit:read`; it does not automatically grant finance-read or access to private documents.

A governance title such as Treasurer, Chairperson or finance committee member does not directly grant permissions. A governance decision may be referenced as source evidence or approval-policy authority, but the service must validate the current, relevant authority server-side and persist the governance resolution/policy version used. Do not rely on a front-end title or stale client snapshot.

### 7.2 Approval controls

- Requester cannot approve their own payment/adjustment.
- Requester and executor should be separated when policy requires; explicit policy may require approver/executor separation too.
- A member with multiple administrative roles is still one actor for conflict checks.
- Approval policy version and assigned approvers are snapshotted on submission.
- Permission revocation and inactive membership take effect on the next action.
- Changes to amount, payee, purpose, account allocation, project, currency or evidence after approval require reapproval when materiality rules say so; baseline recommendation is require reapproval for all these fields.
- Reject decisions require a reason; approver identity and time are immutable.
- Approval thresholds, stage structure, delegation, committee authority and dual-control rules are configurable, not inferred universally.
- Governance and administrative rules must not allow bypass of platform integrity, tenant isolation or immutable-record rules.

### 7.3 Permission matrix — proposals only

None of the identifiers below is currently active. They are proposals aligned to `docs/API_ARCHITECTURE.md`; exact keys, scopes and role assignment need approval and must be added only through a later authorized permission-catalogue task.

| Proposed permission | Operations | Additional policy gate |
|---|---|---|
| `finance:read` | Read allowed finance setup and summaries | Record-level financial visibility; not automatically audit access |
| `finance:configure` | Manage settings, accounts, periods and receipt configuration | No changing a referenced account; config changes versioned; period/initial setup may need approval |
| `contributions:create` | Record contribution receipt/expected item | Organization policy controls direct vs pending verification |
| `contributions:verify` | Independently confirm/reject contribution | Cannot verify own submission |
| `income:create` | Record donations, grants and other income | Server-selected source mapping; verification policy applies |
| `expenses:create` | Record expenses/source detail | Source must be approved/paid or follow configured expense path |
| `payments:request` | Create, edit draft and submit payment request | Requester cannot approve own request |
| `approvals:read` | Read assigned or otherwise authorized approval workflows | Financial details minimized according to assignment |
| `approvals:decide` | Approve/reject assigned workflow step | Assignment valid; separate actor; reason on rejection |
| `payments:execute` | Record externally executed payment | Approved request, permitted amount, unique reference; does not execute funds |
| `accounting:read` | Read journal, account ledger and trial balance | Sensitive account/member details remain scoped |
| `accounting:post` | Restricted manual journal or explicitly reviewed posting operation | Prefer no generic user-supplied lines; independent approval and exact balance checks |
| `finance:adjust` | Request/approve controlled adjustment | Immutable reason and new entry; separation of duties |
| `finance:reverse` | Request/approve reversal | Original immutable; separate reversal entry |
| `finance:reconcile` | Prepare/match reconciliation | Cannot certify own reconciliation where reviewer required |
| `finance:reconcile:approve` | Certify or reopen reconciliation | Independent reviewer and documented variance |
| `financial-periods:close` | Request/approve close and controlled reopen | All close checks and authority snapshot required |
| `reports:finance:read` | Read approved financial statements and governance summaries | Report-level and row/field scope; not all raw member data |
| `reports:finance:export` | Create/download finance exports | Export audit, access expiration, privacy controls |
| `receipts:issue` | Issue/reissue/void receipts | Approved receipt policy and append-only numbering/history |

### 7.4 Finance-role cardinality conflict

`PROJECT_DESIGN.md` states that a user should be assigned only one finance-related role in the same CBO, but it does not define the complete “finance-related role” set or conflict rules. Existing RBAC permits multiple roles, and the active permission catalogue has no finance permissions. Before enforcement, approve whether this restriction is required, how it applies to custom roles and temporary assignments, and whether it is a role-count restriction or a conflict-of-duties rule. In all cases, enforce operation-level segregation (e.g. no self-approval) independently of role titles.

## 8. Proposed API architecture

All routes below are design proposals under `/api/v1`; finance routes are not currently mounted. Use the existing response/error envelope, authenticated cookie/session model, CSRF header for mutation, explicit organization path scope, permission dependency, active membership checks and `Idempotency-Key` for retry-sensitive creates.

### 8.1 Finance setup

| Method | Proposed route | Purpose | Proposed authorization |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/finance/settings` | Read active settings/version | `finance:read` |
| `PUT` | `/organizations/{organizationId}/finance/settings` | Submit a new effective settings version | `finance:configure`; approval may be required |
| `GET` | `/organizations/{organizationId}/finance/accounts` | List/search chart of accounts | `finance:read` |
| `POST` | `/organizations/{organizationId}/finance/accounts` | Create account | `finance:configure` |
| `GET` | `/organizations/{organizationId}/finance/accounts/{accountId}` | Account detail and safe metadata | `finance:read` |
| `PATCH` | `/organizations/{organizationId}/finance/accounts/{accountId}` | Update mutable draft/unreferenced metadata only | `finance:configure` |
| `POST` | `/organizations/{organizationId}/finance/accounts/{accountId}/archive` | Archive unused or closed account | `finance:configure` |
| `GET` | `/organizations/{organizationId}/finance/periods` | List periods and state | `finance:read` |
| `POST` | `/organizations/{organizationId}/finance/periods` | Create period | `finance:configure` |
| `POST` | `/organizations/{organizationId}/finance/periods/{periodId}/close` | Request/run close validation | `financial-periods:close` |
| `POST` | `/organizations/{organizationId}/finance/periods/{periodId}/reopen` | Request controlled reopen | `financial-periods:close`; separate approval |
| `POST` | `/organizations/{organizationId}/finance/opening-balances` | Prepare opening entry | `finance:configure`; separate reviewer/approval |
| `POST` | `/organizations/{organizationId}/finance/opening-balances/{openingId}/post` | Post reviewed opening balance | `accounting:post`; idempotency |

### 8.2 Contributions and income

| Method | Proposed route | Purpose | Proposed authorization |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/contributions` | Filter/paginate actual and expected records | `finance:read` |
| `POST` | `/organizations/{organizationId}/contributions` | Record actual contribution | `contributions:create`; idempotency |
| `POST` | `/organizations/{organizationId}/contributions/obligations` | Create expected obligation if approved for release | `contributions:create`; idempotency |
| `POST` | `/organizations/{organizationId}/contributions/{contributionId}/verify` | Verify/reject source receipt | `contributions:verify`; independent actor |
| `POST` | `/organizations/{organizationId}/contributions/{contributionId}/receipts` | Issue receipt | `receipts:issue`; idempotency |
| `GET` | `/organizations/{organizationId}/contributions/{contributionId}/receipts` | List current and superseded receipt references | `finance:read` |
| `GET` | `/organizations/{organizationId}/members/{memberId}/financial-statement` | Member-specific contribution statement | `finance:read` plus record-level permission; member self-access policy pending |
| `GET` | `/organizations/{organizationId}/finance/income` | List income records | `finance:read` |
| `POST` | `/organizations/{organizationId}/finance/transactions/income` | Record donations/grants/other income and generate posting per basis | `income:create`; idempotency |
| `POST` | `/organizations/{organizationId}/finance/income/{incomeId}/verify` | Independently verify income evidence if required | `contributions:verify` or an approved income-specific key |

The existing `/contributions` paths are already listed in API architecture, but the contribution entity is in `members.py` and no contribution routes exist. Proposed naming should converge on one public contribution resource; do not expose both `/contributions` and a duplicate member-finance contribution API.

### 8.3 Expenditure, payments and approvals

| Method | Proposed route | Purpose | Proposed authorization |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/finance/expenses` | List recorded expenses and source status | `finance:read` |
| `POST` | `/organizations/{organizationId}/finance/transactions/expense` | Record approved/authorized expense source | `expenses:create`; idempotency |
| `GET` | `/organizations/{organizationId}/payments/requests` | Filter/paginate requests | `finance:read` or assignment scope |
| `POST` | `/organizations/{organizationId}/payments/requests` | Create draft request | `payments:request`; idempotency |
| `GET` | `/organizations/{organizationId}/payments/requests/{requestId}` | Request, version and approval/execution summary | `finance:read` or participant/assignment access |
| `PATCH` | `/organizations/{organizationId}/payments/requests/{requestId}` | Change draft only | `payments:request`; version check |
| `POST` | `/organizations/{organizationId}/payments/requests/{requestId}/submit` | Freeze version and instantiate approval | `payments:request`; idempotency |
| `GET` | `/organizations/{organizationId}/approvals` | Assigned/authorized approval queue | `approvals:read` |
| `GET` | `/organizations/{organizationId}/approvals/{approvalId}` | Policy version, stages and decisions | `approvals:read` |
| `POST` | `/organizations/{organizationId}/approvals/{approvalId}/decisions` | Approve/reject assigned stage | `approvals:decide`; idempotency; CSRF |
| `POST` | `/organizations/{organizationId}/payments/requests/{requestId}/executions` | Record external payment execution | `payments:execute`; idempotency |
| `GET` | `/organizations/{organizationId}/payments` | Read executions and payment states | `finance:read` |

Execution records should support partial payments only if approved. If supported, define exact amount allocation, maximum total executable amount, under/overpayment correction and remaining balance rules before implementation.

### 8.4 Accounting, reconciliation and reports

| Method | Proposed route | Purpose | Proposed authorization |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/finance/transactions` | Unified source transaction search | `finance:read` |
| `GET` | `/organizations/{organizationId}/finance/journal-entries` | Read posted entries and source links | `accounting:read` |
| `GET` | `/organizations/{organizationId}/finance/journal-entries/{entryId}` | Entry plus read-only lines and history | `accounting:read` |
| `GET` | `/organizations/{organizationId}/finance/accounts/{accountId}/ledger` | Paginated account history/running balance | `accounting:read` |
| `POST` | `/organizations/{organizationId}/finance/transactions/{transactionId}/adjustments` | Request controlled adjustment | `finance:adjust`; idempotency |
| `POST` | `/organizations/{organizationId}/finance/transactions/{transactionId}/reversals` | Request controlled reversal | `finance:reverse`; idempotency |
| `GET` | `/organizations/{organizationId}/finance/reconciliations` | List account/period reconciliation records | `finance:read` |
| `POST` | `/organizations/{organizationId}/finance/reconciliations` | Start reconciliation from statement evidence | `finance:reconcile`; idempotency |
| `GET` | `/organizations/{organizationId}/finance/reconciliations/{reconciliationId}` | Review lines, matches and differences | `finance:read` or reconciliation assignment |
| `PUT` | `/organizations/{organizationId}/finance/reconciliations/{reconciliationId}/matches` | Record match decisions | `finance:reconcile`; version/locking |
| `POST` | `/organizations/{organizationId}/finance/reconciliations/{reconciliationId}/submit` | Submit prepared reconciliation | `finance:reconcile` |
| `POST` | `/organizations/{organizationId}/finance/reconciliations/{reconciliationId}/decision` | Approve/reject reconciliation | `finance:reconcile:approve`; independent actor |
| `GET` | `/organizations/{organizationId}/reports/finance/trial-balance` | Trial balance as of a date/period | `reports:finance:read` |
| `GET` | `/organizations/{organizationId}/reports/finance/income-expenditure` | Income and expenditure statement | `reports:finance:read` |
| `GET` | `/organizations/{organizationId}/reports/finance/balance-sheet` | Position statement where supported by selected basis | `reports:finance:read` |
| `GET` | `/organizations/{organizationId}/reports/finance/contributions` | Expected/received/outstanding contributions | `reports:finance:read` |
| `GET` | `/organizations/{organizationId}/reports/finance/governance-summary` | Approved-period summary for governance review | `reports:finance:read`; may require governance policy |
| `POST` | `/organizations/{organizationId}/exports` | Create authorized report export using shared export infrastructure | `reports:finance:export`; idempotency |

No endpoint may return a client-authored account balance as the authoritative ledger balance. Running balances and report totals are computed from posted journal lines under organization, currency, date and basis filters. Paginate large ledgers and cap page sizes.

### 8.5 Request/response schema requirements

Use strict Pydantic schemas with `extra='forbid'` semantics and mirror the OpenAPI contract. Money is a decimal string, never a JSON binary floating-point number.

| Schema | Required fields and validation |
|---|---|
| `FinanceSettingsUpdateRequest` | `functional_currency`, `accounting_basis`, `effective_date`; accepted enum and active version; never accepts computed balance or current policy actor |
| `FinancialAccountCreateRequest` | `code`, `name`, `classification_id`, `currency`, optional `parent_id`; validate same tenant, classification, code uniqueness and acyclic hierarchy |
| `FinancialPeriodCreateRequest` | `name`, `period_start`, `period_end`; end >= start and no disallowed overlap; organization calendar version |
| `ContributionCreateRequest` | Existing contract: `amount`, `currency`, `contribution_type`, `accounting_date`, optional `member_id`, `description`; proposal adds external reference/method, obligation allocations and document IDs only after schema review |
| `ContributionVerificationRequest` | `decision`, required rejection reason, evidence references; actor/verified time server derived |
| `IncomeCreateRequest` | `amount`, `currency`, `accounting_date`, `description`, source classification/reference, optional project and supporting document references; no journal lines |
| `PaymentRequestCreateRequest` | Existing contract: `amount`, `currency`, `purpose`, `request_date`, optional project/documents; support itemized line allocation only after approving contract and sum validation |
| `PaymentRequestUpdateRequest` | Mutable request fields plus `expected_version`; draft state only |
| `PaymentExecutionRequest` | Existing contract: timezone-aware `executed_at`, `payment_method`, `reference`, supporting documents; if partials approved, explicit positive amount/currency and server validation against approved amount |
| `ApprovalDecisionRequest` | `decision` (`approved`/`rejected`), reason where required, assignment/version identifier if approved; actor and authority server derived |
| `AdjustmentRequest` | `reason`, `effective_date`, evidence and proposed correction description; no replacement balance |
| `ReversalRequest` | Existing contract: non-empty `reason`, optional `effective_date`; partial/full semantics explicitly determined server-side by policy |
| `ReconciliationCreateRequest` | `account_id`, `period_id` or cut-off range, `statement_document_id`, statement opening/closing amounts, currency and source reference |
| `ReconciliationMatchRequest` | Statement item IDs and posted transaction IDs; no client-supplied ledger total; optimistic `expected_version` |
| `JournalEntryCreateRequest` | Existing OpenAPI allows `accounting_date`, `description`, and `lines`. Recommended contract split: source-specific posting requests omit lines; tightly restricted manual journal adjustments (if approved) have controlled line schemas and server-side rebalance/period checks |
| Report query | Date/period range, currency, basis/version, grouping, pagination; all values validated and echoed in report metadata |

Responses include stable resource ID, organization ID where established, status, source/ledger references, timestamps, version, pagination where collection, and no secret internal policy details. Keep actual financial amounts/identity detail out of generic error text.

### 8.6 Error and concurrency contract

Use established envelope and status conventions:

- `401` missing/invalid session; `403` permission/approval assignment failure.
- `404` resource absent in tenant scope.
- `409` duplicate reference, idempotency conflict, stale version, duplicate posting, closed period, invalid state transition, limit/approval conflict, unbalanced derived entry.
- `422` invalid amount/currency/date, malformed reference or policy input.
- `429` rate limit where sensitive mutation/export warrants it.

Mutations use `Idempotency-Key` and organization+actor+operation scoped persistence. Same key/same canonical payload returns the original result. Same key/different payload returns `409 IDEMPOTENCY_CONFLICT`. Persist key and result atomically with the operation; expiry/retention is pending policy.

Use row locks (`SELECT ... FOR UPDATE`) on source request, period, account/config version and approval instance for state transitions. Use optimistic record versions for draft edits and reconciliation matches. A race to approve, execute, post, close or reverse must have one winner; losers receive a conflict and no partial side effects.

## 9. Service and transaction boundaries

Keep routes thin. Recommended service boundaries:

| Service | Responsibilities |
|---|---|
| Finance configuration service | Version settings, chart and period changes; ensure referenced accounts and periods are protected |
| Contribution/income service | Expected obligation, receipt, verification, allocation, receipt issue, source idempotency |
| Expenditure/payment service | Draft, submit, immutable approval snapshot, execution record and source state |
| Approval service | Validate policy version, assignment, conflicts, step transitions, no self-approval and audit |
| Posting service | Resolve server-side account mapping, create source transaction, entry/lines/link, enforce period and balanced journal |
| Adjustment/reversal service | Validate original posting, approvals, effective date and append compensating entries |
| Reconciliation service | Statement evidence, line matching, review, computed balance/variance and certification |
| Reporting service | Read-only ledger aggregation, consistent accounting basis/config snapshot, report run/export permissions |
| Financial audit/notification adapter | Append audit/change records and transactional outbox events |

Transactional operations:

- Receipt/income confirmation and accounting posting: source state + financial transaction + journal entry + lines + links + receipt/audit/outbox atomically.
- Payment execution and posting: lock approved request; validate remaining approved amount; insert execution/source/ledger posting/audit/outbox atomically.
- Approval decision: lock approval instance/step; validate assignment and policy snapshot; append immutable decision; transition instance/step; audit/outbox atomically.
- Reversal/adjustment posting: original lock + approval + new reversal/adjustment + reversing journal + links + audit atomically.
- Reconciliation certification: lock reconciliation/account/period; recompute ledger balance; validate unmatched items/variance; append certification and audit atomically.
- Period close: lock period; run validation against a consistent database snapshot; store close report/run metadata and close state/audit atomically.

External notifications/documents are not sent inside a long database transaction. Persist outbox/integration tasks with state changes and retry idempotently. File content is stored in private document storage; relational transactions retain references/checksums only.

## 10. Accounting integrity controls

### 10.1 Posting invariants

Before posting, the service and database must establish:

- At least two valid journal lines.
- Each line has exactly one positive debit or credit; no negative values.
- Sum of debit equals sum of credit at the ledger's exact precision.
- Currency and organization functional-currency policy is satisfied.
- Every account is active and belongs to the same organization.
- Every period belongs to the organization, contains accounting date and is open.
- Source operation has required authorization, approval, verification and evidence.
- Source has not already been posted (unique source operation/idempotency constraint).
- Posting rule and finance-settings versions are recorded.
- Transaction, source, entry, lines, linkage and audit commit together.

PostgreSQL deferred constraint trigger or equivalent database validation must check entry balance after all lines are inserted but before commit; application validation alone is insufficient. Service role used for normal requests must not bypass RLS or integrity triggers.

### 10.2 Immutability and correction

- Draft/request data may be edited only in allowed workflow states and with expected version.
- Approval decisions, verifications, receipt issue/void history, posted sources, posted entries, posted lines, payment executions and reconciliations are append-only.
- No ordinary update/delete endpoint exists for posted records.
- Reversal creates equal and opposite new journal lines; adjustment creates new approved correcting lines; original remains intact.
- A posted row's organization, source, currency/date, amount or status must not be rewritten to simulate correction.
- Database privileges/triggers protect sensitive posted records even if a service has a bug.
- Existing trigger state semantics must be aligned with the recommendation to leave original `posted` rows unchanged.

### 10.3 Precision, duplicate prevention and amounts

- Parse decimal strings into `Decimal`; reject NaN, infinity, excessive scale, negative values and invalid zero values where zero is not meaningful.
- Quantize according to an approved currency scale policy before persistence; never use binary floats for totals.
- Use `NUMERIC(20,4)` foundation consistently until reviewed; check whether its range and scale meet all approved currencies.
- Use unique external transaction references within approved organization/account/method scope; allow repeated references only if the organization explicitly approves the scope.
- Idempotency keys protect retries; they do not replace business uniqueness rules.
- Validate total request-line amount equals request amount; partial execution sum cannot exceed approved request.
- Use signed debit/credit sides, not negative amount records; reversals are new opposite journal postings.

## 11. Security, tenancy, privacy and audit

### 11.1 Tenant isolation

- Every finance-owned table has non-null `organization_id`, RLS and transaction-scoped `app.current_organization_id`.
- Require active membership and server-side finance permission/record scope for every request.
- Never trust path organization ID, request IDs, member IDs, account IDs, policy IDs, project IDs or document IDs before same-organization lookup.
- Add composite FKs for all organization-owned parent/child relations.
- Tenant context is set after identity/membership validation and within the request transaction.
- RLS applies to select/insert/update/delete under the non-bypass application role; maintenance/migration roles remain separate.
- Reports, exports, background jobs and document downloads must set tenant context and re-check current access.

### 11.2 Financial confidentiality

- Minimize collection/storage of payer/payee personal and financial identifiers. Use masked references where possible; never store payment credentials, PINs, card details, online banking passwords or authentication secrets.
- Store evidence in private document storage; require permission and organization scope on metadata and each download.
- Limit audit/export visibility separately from transaction mutation permissions.
- Restrict member financial statements and donor details to explicit record/report scopes.
- Avoid precise amounts and sensitive references in notifications, logs, URLs and generic audit metadata.
- Exports are tenant-restricted, time-limited, access-audited and deleted according to approved retention policy.
- External integrations require separate threat model, consent, credential storage, webhook authentication, replay protections and reconciliation design.

### 11.3 Audit events

Use the existing append-only audit system. At minimum record:

- Financial settings/account/period creation, change, archive, close, reopen and opening balance.
- Contribution/obligation create, update while draft, verify/reject, allocation, receipt issue/reissue/void.
- Income/expense create, verify, submit, approve/reject, post and correction.
- Payment request submission/version changes, every approval decision, cancellation, execution and failed/conflicting execution attempt where security-significant.
- Journal post, link, adjustment, reversal and source relationship.
- Reconciliation import, matching/unmatching, variance, submit, certification, reopen and evidence access when required.
- Report/export creation, download and failure; audit source/filter identifiers, not full statement contents.
- Authorization denials for sensitive operations without leaking account data.

Each event carries actor, organization, request/correlation ID, resource type/ID, action/outcome, timestamp, policy/config version where applicable and safe references. Never log secrets, complete bank/account numbers, document bodies or individual credentials. Audit history must be read-only to ordinary APIs and separately permissioned.

### 11.4 Retention and deletion

Financial/legal retention durations and deletion obligations are unresolved and require applicable Kenyan requirements and organization policy validation. Until approved:

- Do not hard-delete posted accounting records, decisions, receipts or supporting-document references through application APIs.
- Archive rather than delete chart accounts/configuration once referenced.
- Keep tenant closure/retention/export rules distinct from everyday record removal.
- Implement legal hold and secure data-retention controls only after policy and law review.

## 12. Notifications

Use existing `notifications`, `notification_deliveries` and preferences:

- Payment request submitted and assigned approval needed.
- Approval decision, rejection reason available to authorized requester.
- Request returned for changes or cancelled.
- Payment execution recorded; do not claim funds cleared unless independently confirmed.
- Contribution receipt recorded/verified/rejected and receipt available.
- Contribution due/reminder only if obligations and communication consent/policy are approved.
- Reconciliation variance or review needed.
- Period close prerequisites incomplete, close approval requested or period closed.
- Finance report prepared for an authorized governance meeting.
- Export ready/expired.

Notification events are idempotent and committed to an outbox with the financial state change. Notification content contains minimal context and links to the authorized workspace. Do not include protected personal or financial details in push/email previews. Preserve the existing full-height right-side notification drawer and loader as frontend requirements; they are not implemented or changed in this design block.

## 13. Reporting requirements

Initial finance reports should be understandable, reproducible and based on posted journal entries:

| Report | Minimum information | Controls |
|---|---|---|
| Financial overview | Current period income/expenditure totals, cash/bank account balances, pending approvals and unreconciled accounts | Display currency, accounting basis, period and last-updated date; never mix draft and posted without clear labels |
| Member contribution statement | Expected, received, verified, allocated and outstanding amount for the selected member/period | Explicit role/record access; distinguish obligation from received cash |
| Account ledger | Date, source/reference, description, debit, credit, running balance, reversal link | Paginated and sortable; posted entries only by default |
| Trial balance | Per-account debit/credit ending balances and totals | As-of date and basis; totals balance; export preserves filters/version |
| Income and expenditure statement | Income/expense category totals for a selected period | Basis clearly displayed; use approved classification |
| Balance sheet / statement of financial position | Assets, liabilities and accumulated funds at date | Applicable only when the accounting basis/chart design supports it; accountant review required |
| Reconciliation status | Statement cut-off, computed ledger amount, statement amount, variance, unmatched entries and reviewer | Reader may not edit underlying statement evidence |
| Governance financial summary | Period income/expenditure, balance summaries, important variances and open approval totals | Approved policy controls meeting visibility; exclude member-level details unless authorized |
| Approval/activity history | Request, approval steps, decisions, execution/posting/reversal links | Actor/action/time visible to authorized staff and reviewers |

All reports must use server-computed data, tenant filters, selected functional currency and a fixed finance-settings/accounting-basis version. Report totals should be traceable to ledger/source IDs. Export outputs require the same authorization as interactive reports.

## 14. Frontend requirements (design only)

The finance workspace should serve finance officers, approvers, members with approved self-access, and auditors without presenting every user with sensitive detail.

### 14.1 Main navigation and journeys

1. **Financial overview:** period and basis selectors, concise totals, unresolved approvals/reconciliation items, recent activity. No generic card wall or fabricated balances.
2. **Contributions and income:** member/source/date/status filters; expected vs received distinction; accessible contribution entry, verification queue, receipt view/reissue history.
3. **Expenditure and approvals:** request list grouped by draft/pending/approved/rejected/executed; itemized details, evidence, assigned approver actions, independent executor recording.
4. **Account ledger:** account selector, range, status and source filters; debit/credit columns, running balance, entry detail, source and reversal link.
5. **Supporting documents:** private invoice/receipt/voucher links with role-controlled access; upload progress/errors; no public storage URL exposure.
6. **Reconciliation:** statement record selection, import/manual lines, match/unmatch process, variance and reviewer confirmation. Make external evidence and calculated ledger amounts visibly distinct.
7. **Reports:** trial balance, income/expenditure, statement of financial position where approved, contribution statements and governance summaries; each states currency, basis, date and authorization.
8. **Finance setup:** settings/version, chart hierarchy, period calendar, opening balance preparation; high-risk actions include review/confirmation and source audit.

### 14.2 Interaction and accessibility

- Mobile-first responsive tables become readable row summaries or controlled horizontal tables without hiding status/amount labels.
- Amount entry uses currency-aware labels, decimal strings, client usability validation and server-side validation errors.
- Never put a calculated balance in an editable form control.
- Require explicit confirmations for submission, approval, execution recording, posting, reversal, reconciliation certification and period close.
- Clearly distinguish `draft`, `pending approval`, `approved`, `recorded`, `verified`, `posted`, `executed`, `reversed`, `rejected`, `reconciled`, `closed` and `locked`.
- Show actor/time/source and immutable correction links in detail views.
- Support keyboard navigation, visible focus, semantic headings/table captions, accessible form labels/errors and reduced-motion preferences.
- Provide loading, empty, permission-denied, stale-version, validation, network, success and conflict states; never use success-shaped mock data.
- Frontend permission checks control visibility only. The API remains the authorization boundary.
- Use the existing custom animated OpenKundi loader and full-height right-side notification drawer; do not implement them in this block.
- Use OpenKundi colors and type hierarchy, light mode by default, dark theme support, sparing status accents and no decorative financial charts that imply unverified accuracy.

## 15. Recommended implementation sequence

The project workflow is frontend-first, but accounting data and constraints require architecture review before implementation. Each phase proceeds only after owner approval:

1. **Product/policy review:** validate workflows with CBO members, finance officers, governance bodies and accounting/legal advisers; resolve basis, functional currency, contribution obligation, approval thresholds, role separation, period calendar and retention.
2. **Frontend workflow prototype/specification:** define responsive screens, error/empty/loading/permission states and end-to-end user journeys with no fabricated live transaction behavior.
3. **API contract:** reconcile `API_ARCHITECTURE.md` and `openapi.yaml`, fix journal-line trust mismatch, approve proposed finance permissions, typed errors, version/idempotency semantics and report filters.
4. **Database integrity review:** map the existing models to approved contract; prioritize composite FKs, typed source links, decimal/date types, policy snapshots, balance triggers, period overlap/lock rules, immutability and idempotency.
5. **Backend finance services:** implement setup/chart/periods, then contributions/income, approvals/payments, posting/adjustments/reversals and reconciliation/reporting in cohesive stages.
6. **Migrations and RLS:** only after design approval; maintain old data, perform migration/downgrade checks, install deferred balance checks, immutable-record controls and tenant tests.
7. **Integration and frontend:** connect only to actual supported APIs; preserve cookie auth/CSRF and avoid tokens in browser storage.
8. **Automated testing:** PostgreSQL tests for balances, precision, idempotency, concurrent approvals/execution/posting, period locks, reversals, RLS, inactive membership, permission revocation, conflict-of-interest, document scope and reports.
9. **Documentation and operational readiness:** update database/API/authorization/security/installation/environment/changelog docs; define backups, retention, reconciliation support and release checks.

No production use should be claimed until migration, review and test evidence support the selected accounting policy and financial controls.

## 16. Outstanding decisions requiring approval

### Product and accounting

1. Select default and permitted accounting basis (cash/accrual), effective-date changes and treatment for grants, restrictions, in-kind contributions, prepayments and assets.
2. Confirm functional-currency policy, multi-currency support, rounding/scale rules and exchange-rate source; current schema cannot safely post multi-currency lines.
3. Define organization financial year/period calendar, period overlap prohibition, close checklist, lock and controlled reopen policy.
4. Determine whether expected dues/pledges and recurring contribution schedules are in the first CBO release.
5. Define direct vs independent verification by income/contribution source, receipt numbering, receipt issue/void/reissue semantics and external-reference uniqueness.
6. Define payment partial execution, payee data minimization, spending limits, budget checks and whether vendor/payee records are in scope.
7. Define opening balance import, source evidence and independent approval.
8. Confirm reconciliation sources, statement import formats, matching tolerances and variance approval threshold.
9. Validate trial-balance, income/expenditure and balance-sheet terminology/reporting with a qualified accountant; do not claim statutory compliance.
10. Set financial record, receipt, document, audit, export and tenant-closure retention periods.

### Authorization and governance

11. Approve final finance permission identifiers and which roles may receive them. Keep proposed identifiers inactive until explicitly approved.
12. Resolve Project Design's "one finance-related role per member" requirement and define finance-role/conflict classes for custom/temporary roles.
13. Define approval thresholds, stages, parallel/sequential rules, quorum where governance decisions apply, delegations, self-approval exclusions and requester/approver/executor separation.
14. Define how CBO governance resolutions authorize a finance approval policy or specific exceptional transaction; governance positions do not grant application permissions.
15. Decide whether auditors may view transaction-level records/reports or only audit events; current auditor assignment grants `audit:read` only.
16. Define whether members may see their own contributions and whether a member without a login can receive a paper/export statement.

### Architecture and API

17. Approve a canonical relationship among source records, `financial_transactions`, journal entries and approval instances.
18. Choose typed FK/table designs for generic approval references, report-run metadata, idempotency storage, receipt history and reconciliation line history.
19. Reconcile OpenAPI direct journal line request with backend-generated posting requirement; determine if restricted manual journals belong in first release.
20. Resolve posted original `status='reversed'` wording against current immutable trigger behavior; recommendation is original immutable with linked reversal events.
21. Confirm whether shared `export_jobs` sufficiently preserve finance report parameters and permissions.
22. Determine ownership of notification delivery/outbox retries and policy for amount visibility in notification drawer.
23. Confirm applicable Kenyan requirements for the specific CBO registration type and adopted constitution with appropriate domain/legal advice; no universal legal assumption is made here.

## 17. Validation checklist

- [x] Existing `financial_accounts`, `financial_periods`, journal, transaction, income/expense, contribution, payment, adjustment, reversal, reconciliation and approval structures were inspected for reuse.
- [x] Duplicate ledger/system is not proposed.
- [x] Finance routes and active finance permissions are identified as absent; design-time paths are not represented as implemented.
- [x] Double-entry generation, atomic posting, balance enforcement, precision, idempotency, reversals and immutable history are specified.
- [x] Request/approval/execution/posting are distinct and self-approval is prohibited.
- [x] Governance positions, administrative permission and transaction approval authority remain separate.
- [x] Tenant ownership, RLS, composite relationships, audit, private documents and exports are addressed.
- [x] Missing entities and existing field/FK/trigger/API-contract mismatches are explicitly identified.
- [x] Frontend requirements preserve the custom loader and right-side notification drawer without implementing components.
- [x] Scope excludes banking, loans, interest, payment processing, full ERP and donor CRM.
- [ ] Database/API/permission/policy proposals require owner and domain-appropriate approval before implementation.
- [ ] `git diff --check` must pass before this design block is considered complete.
