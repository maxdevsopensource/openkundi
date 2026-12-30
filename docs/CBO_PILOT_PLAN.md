# OpenKundi Controlled CBO Pilot Plan

**Status:** Test-only pilot preparation. This document does not authorize production deployment or activate proposed permissions.

**Pilot type:** Controlled organizational testing environment  
**Pilot scope:** Small number of synthetic CBO test organizations  
**Production release:** Not authorized by this plan

## 1. Objectives

The pilot will:

- Validate organization onboarding and initial-administrator guidance.
- Exercise membership, governance, meeting and financial workflows.
- Verify permission visibility and segregation of duties.
- Confirm that tenant isolation prevents cross-organizational access.
- Identify usability, error-handling, accessibility and mobile issues.
- Produce severity-ranked defects and an approved change backlog.

The pilot will not:

- Use real CBO member or financial records.
- Deploy to a production financial environment.
- Activate proposed governance or finance permissions.
- Introduce banking, SACCO, loan or Chama workflows.
- Treat synthetic success as statutory, legal or accounting approval.

## 2. Entry criteria

Before pilot participants are onboarded:

- A dedicated PostgreSQL test database is available.
- The test environment uses unique pilot-only credentials and secrets.
- Alembic migrations run successfully from base to head.
- PostgreSQL RLS and cross-tenant tests pass.
- The frontend and backend start from the same tested revision.
- No participant can access production credentials or storage.
- Proposed permissions remain absent from the active catalog.
- Pilot users receive a synthetic-data consent and acceptable-use notice.
- Feedback intake and incident reporting channels are active.

## 3. Organization onboarding

### 3.1 Initial administrator procedure

1. Register a pilot account using a synthetic email.
2. Sign in and create or accept the synthetic organization.
3. Confirm organization name, country, currency and time zone.
4. Use the organization overview checklist to review identity, governance and finance.
5. Review the organization profile and workspace settings guidance.
6. Configure only implemented governance capabilities.
7. Create synthetic members and membership assignments.
8. Assign existing active roles only; do not grant proposed permissions.
9. Record a synthetic contribution or income example only after finance setup is configured.
10. Exit with an audit record and secure session revocation.

Account registration UI remains explicitly unavailable until the complete verification workflow is connected.

### 3.2 Guidance rules

- The overview must identify whether the organization is selected.
- Proposed operations must display pending approval or unavailable states.
- The UI must not imply that a payment was made or a journal was posted until the backend response confirms it.
- Draft, pending, rejected, posted, executed and reversed states must remain visually distinct.

## 4. Synthetic test organization profiles

These are fictional profiles. Names and identifiers must not resemble or represent real organizations.

| Profile | Size | Governance | Finance scenario |
|---|---|---:|---|
| `PILOT-NORTH-SYNTH-01` | 8 members | One chair, secretary and treasurer office; 3-person committee | Monthly synthetic contributions, one approved payment and one reconciliation |
| `PILOT-COAST-SYNTH-02` | 25 members | Chair, vice-chair, secretary, treasurer and 5-member committee | Multiple contribution types, income record, expense and trial balance |
| `PILOT-URBAN-SYNTH-03` | 60 members | Two committees and separate meeting secretary | Larger meeting, quorum, motion/vote and action workflow with synthetic records |

Use deterministic synthetic member identifiers such as `SYNTH-MEMBER-001`; never use personal IDs or real financial references.

### 4.1 Test roles

| Account | Synthetic role | Active permissions in current pilot |
|---|---|---|
| `pilot-admin-1` | Organization Administrator | Existing active membership, role and audit permissions |
| `pilot-member-1` | General Staff or Volunteer | Minimum active membership access; no finance/governance mutations |
| `pilot-finance-1` | Finance Officer template | No permissions until finance identifiers are approved |
| `pilot-governance-1` | Governance user | Existing active permissions only; proposed governance permissions remain inactive |
| `pilot-auditor-1` | Narrow auditor assignment | `audit:read` only where enabled |

Role titles do not grant permissions. Every protected operation remains server-authorized.

## 5. Permission and policy approval register

| Decision | Current classification | Pilot behavior |
|---|---|---|
| Governance permission identifiers | Proposed/unresolved | Inactive |
| Governance role grants | Proposed/unresolved | No automatic grants |
| Finance permission identifiers | Proposed/unresolved | Inactive |
| Finance role grants | Proposed/unresolved | No automatic grants |
| Secret ballots | Proposed/pending approval | Do not treat a result as legal if confidentiality workflow is incomplete |
| Proxy participation | Proposed/pending approval | Defer proxy operations |
| Financial approval thresholds | Proposed/unresolved | No spending thresholds; approval policy must be configured explicitly |
| Accrual recognition | Proposed/unresolved | Accrual posting unavailable |
| Opening balances | Proposed/unresolved | Opening-balance posting unavailable |
| Receipt numbering/legal requirements | Proposed/unresolved | Backend uses opaque test receipt references only |
| Reconciliation variance | Proposed/unresolved | Variance visible; no owner approval threshold is inferred |
| Period close/reopen authority | Proposed/unresolved | Existing route behavior remains permission-gated and cannot assume approval |

No proposed identifier may be added to `PERMISSIONS_BY_KEY` or seeded into a role during pilot setup.

## 6. Pilot test scenarios

### P1 — Organization onboarding

**Steps:** Sign in, select or create a synthetic organization, open the overview and review the setup checklist.

**Acceptance:**

- The organization is tenant-scoped.
- Administrator onboarding does not imply that members or finance are configured.
- Synthetic-data guidance is visible.
- Unavailable setup actions are clearly labeled.

### P2 — Member and membership management

**Steps:** Create synthetic memberships, invite inactive test accounts and revoke or suspend access.

**Acceptance:**

- Active membership is required for workspace operations.
- Revoked or inactive users lose protected access immediately.
- Membership history is preserved.

### P3 — Governance structure and leadership

**Steps:** Create a synthetic structure, body, position and appointment history.

**Acceptance:**

- Governance office holders do not receive RBAC permissions by title.
- Proposer and approver remain distinct.
- Proposed governance permissions do not appear in active role grants.

### P4 — Meeting, quorum and attendance

**Steps:** Create a synthetic meeting, invite participants and record attendance.

**Acceptance:**

- Participant state and quorum status are derived server-side.
- Cross-organization meeting records are inaccessible.
- Eligibility snapshot behavior matches the implemented workflow.

### P5 — Motion, voting and resolution

**Steps:** Create a motion, open a synthetic vote and record the resolution.

**Acceptance:**

- Restricted individual ballots are not exposed through frontend interfaces.
- Eligibility and quorum rules are enforced server-side.
- Resolution and correction history remain traceable.

### P6 — Governance action tracking

**Steps:** Assign an action, submit progress evidence and verify completion.

**Acceptance:**

- Assignee and verifier segregation is enforced where configured.
- Completion evidence is stored as synthetic private data.
- Overdue status and audit events are visible or recorded.

### P7 — Contribution and income

**Steps:** Record a synthetic contribution and income item.

**Acceptance:**

- Money is entered and rendered as a decimal string, not floating-point output.
- Same-tenant member/currency validation applies.
- Verification and posting are separate.
- Duplicate external references are rejected.
- Receipts are issued only after a posted contribution.

### P8 — Expense and payment approval

**Steps:** Create a synthetic expense and payment request, submit it and attempt duplicate self-approval.

**Acceptance:**

- The requester cannot approve or execute their own request.
- An active approval policy is required for submission.
- Duplicate submission uses a stable idempotency result.
- Execution is not a real payment transfer.

### P9 — Ledger and reports

**Steps:** View account ledger, trial balance and income/expenditure report.

**Acceptance:**

- Frontend balances come from server responses.
- No posted journal line is editable.
- Draft and posted states are clearly distinguished.
- Currency and period are visible in report metadata.

### P10 — Reconciliation and reversal

**Steps:** Create a synthetic reconciliation, match a transaction and reverse a posted transaction.

**Acceptance:**

- Reversal creates a linked equal-and-opposite entry.
- The original remains immutable.
- Reconciliation creator cannot certify their own reconciliation.
- Variance status is visible and no unexplained variance threshold is applied.

### P11 — Notifications and audit

**Steps:** Trigger a synthetic approval or payment event and inspect the drawer and audit list.

**Acceptance:**

- Notification content does not expose protected financial or personal details.
- Audit events identify actor, resource, action and outcome.
- Notification read-state limitations are disclosed.

## 7. Synthetic test data policy

All data must use synthetic values:

- Names: `SYNTH` prefix and numeric suffix.
- Emails: `pilot-*` or `synth-*` domains.
- Phone numbers: reserved invalid ranges.
- Financial amounts: fictitious small values.
- References: `SYNTH-*`.
- Documents: generated text or clearly marked test files.

Real identities, bank details, phone numbers, registration records or financial evidence must not be imported.

## 8. Feedback and issue management

Capture findings through a controlled issue register containing:

- Reporter and synthetic organization
- Date and environment revision
- Scenario and reproduction steps
- Browser/device and viewport
- Expected and actual behavior
- Screenshot or sanitized log reference
- Severity
- Classification: defect, usability issue, missing capability or feature request
- Security impact

Severity definitions:

| Severity | Definition |
|---|---|
| Critical | Tenant isolation, authentication, financial integrity or secret exposure |
| High | Major workflow unusable or permission boundary bypass |
| Medium | Incorrect state, repeated confusion or recoverable data-loss risk |
| Low | Cosmetic or minor usability issue |

Defects block the affected pilot scenario; feature requests do not automatically expand scope.

## 9. Security and operational safeguards

- Use a separate pilot database and Redis namespace.
- Bind local services to approved network boundaries.
- Revoke test accounts and sessions at pilot exit.
- Delete or archive synthetic organizations after the approved retention period.
- Use test-only TLS certificates or explicitly isolated local HTTP.
- Do not share `.env` or credentials through issue reports.
- Record every approval, payment and configuration change in audit events.
- Review error logs for secrets and personal data before sharing.
- Document backup procedure and perform a restore test before pilot exit.
- Monitoring must detect health failure and repeated authorization errors.
- Data retention, deletion and participant consent must be confirmed before onboarding.

Backup and recovery, production secret management and production monitoring remain release blockers until verified.

## 10. Entry and exit criteria

### Entry

- Pilot environment is isolated.
- Synthetic organizations and accounts are prepared.
- Required test tools and issue intake are available.
- Existing automated suites pass.
- Proposed permissions remain inactive.

### Exit

- All critical/high pilot defects are resolved or explicitly accepted.
- Acceptance criteria for all required scenarios are recorded.
- Tenant isolation and permission revocation remain passing.
- No real personal or financial data was introduced.
- Synthetic data cleanup or archive approval is completed.
- Outstanding policy approvals are documented.
- Backup/restore evidence is recorded.
- Owner decides whether pilot success is sufficient to proceed to release preparation.

## 11. Outstanding approvals

The following decisions remain owner or domain-appropriate approval items:

- Governance permission identifiers and role grants
- Finance permission identifiers and role grants
- Proxy and secret-ballot rules
- Financial thresholds and approval stages
- Accrual recognition and opening balances
- Receipt format and retention
- Reconciliation tolerance and variance authority
- Period close and reopen authority
- Member self-service financial visibility
- Audit/export scope and data retention

## 12. Documentation updates

This plan should be used with:

- [CBO_RELEASE_READINESS.md](./CBO_RELEASE_READINESS.md)
- [CBO_FINANCIAL_MANAGEMENT_ARCHITECTURE.md](./CBO_FINANCIAL_MANAGEMENT_ARCHITECTURE.md)
- [CBO_GOVERNANCE_POLICIES.md](./CBO_GOVERNANCE_POLICIES.md)
- [AUTHORIZATION.md](./AUTHORIZATION.md)
- [INSTALLATION.md](../INSTALLATION.md)
- [ENVIRONMENT.md](../ENVIRONMENT.md)
