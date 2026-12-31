# OpenKundi CBO Release Readiness

**Status:** Block 23 integration and release-readiness review completed. OpenKundi is suitable for controlled real-world organizational testing, but it is not production-ready until the listed owner approvals and operational safeguards are completed.

## 1. Executive summary

The implemented OpenKundi foundation now connects organization, membership, governance, finance, notification and audit surfaces without activating proposed governance or finance permissions.

Validated:

- Backend and PostgreSQL test suites
- Frontend component suite
- Production frontend build
- Desktop and mobile Playwright smoke tests
- Alembic upgrade/downgrade and head checks
- Docker Compose configuration
- Generated FastAPI OpenAPI
- Ruff, Mypy, TypeScript and `git diff --check`

Release blockers remain:

- Proposed governance and finance permission identifiers are not owner-approved.
- Some workflows are intentionally incomplete or remain design-only.
- Automated backup, restore and recovery procedures are not documented or tested.
- Production CI, deployment, monitoring and secret-management procedures require completion.
- Account verification and policy acceptance, along with several finance/governance history workflows, are not complete.
- Playwright coverage is currently a release smoke suite, not end-to-end PostgreSQL-backed transaction coverage.

## 2. Implemented system review

### 2.1 Organization and identity

- User registration, login, logout, session validation and password recovery are implemented.
- Account registration creates pending-verification accounts; email verification and policy acceptance remain unavailable.
- Organization selection, active membership context and workspace RBAC are implemented.
- Browser sessions use HTTP-only cookies and CSRF validation for state-changing requests.

### 2.2 Governance

- Governance structures, positions, meetings, participants, actions and related backend workflows are implemented or partially implemented behind existing active permissions.
- Secret-ballot confidentiality and governance-specific permissions remain pending dedicated approval.
- Governance office holders do not automatically receive administrative permissions.

### 2.3 Finance

- Finance settings, accounts, periods, contributions, income, expenses, payment requests, approval stages, execution records, reversals, reconciliations, ledger balances and reports have a backend foundation.
- The `/organization/finance` frontend is permission-gated and uses live API endpoints.
- No finance permission is active in the authorization catalog.
- No posted journal line or account balance is submitted for authoritative editing.

### 2.4 Notifications and audit

- Existing notification infrastructure supports organization-scoped in-app notifications.
- Notification listing is implemented; read/unread mutation remains outside the current backend contract.
- Sensitive finance and governance operations should continue to emit organization audit events.

## 3. End-to-end validation status

| Workflow | Status | Evidence |
|---|---|---|
| Organization registration and workspace selection | Implemented/tested | PostgreSQL organization and authorization suites |
| Member and membership management | Implemented/tested | Organization and authorization suites |
| Governance structure and leadership foundations | Implemented/tested | Governance PostgreSQL suite |
| Meetings and attendance | Backend foundations; limited E2E coverage | Governance suites and frontend governance tests |
| Motions, voting and resolutions | Backend foundations; permissions pending | Governance tests and architecture |
| Governance action tracking | Backend/frontend foundations | Governance frontend tests |
| Contributions and income | Backend/frontend foundations | Finance component tests and PostgreSQL suite |
| Expenditure and payment approvals | Backend/frontend foundations | Finance component tests |
| Accounting, ledger and reports | Backend/frontend foundations | Finance tests and PostgreSQL suite |
| Reconciliation and reversals | Backend/frontend foundations | Finance component tests |
| Notifications | Backend/listing and frontend drawer | Notification PostgreSQL and frontend drawer tests |
| Audit history | Implemented/listing foundations | Audit and authorization suites |

## 4. Security findings

### 4.1 Controls validated

- Active organization membership is required for protected organization operations.
- Effective permissions are resolved server-side from role grants and membership status.
- Permission revocation and inactive membership require rerunning authorization checks.
- Tenant context is set transactionally and RLS is forced on approved tenant tables.
- CSRF validation is applied to mutation sessions.
- Browser session credentials remain HTTP-only cookies; the frontend does not store credentials in localStorage.
- Posted financial sources and journal records are protected by database triggers and immutable application behavior.
- Financial posting is server-generated with balance checks, open-period checks and currency consistency.
- Payment approval and execution enforce separate requester/decision/execution paths where implemented.
- The frontend hides mutation controls without a matching active permission.

### 4.2 Findings requiring action

1. Proposed finance permissions are absent from the active catalog. Routes return authorization denial until approved identifiers are activated.
2. Proposed governance permissions are absent from the active catalog. Governance routes conservatively use existing active permissions.
3. No approved finance-role or governance-role grant matrix is active.
4. Secret-ballot confidentiality, proxy participation and several governance policy thresholds need owner/legal approval.
5. Email verification and policy acceptance, notification read-state controls and some governance history/detail views remain unavailable.
6. Browser/session settings require explicit production CORS, trusted-host, secure-cookie and secret configuration.
7. Upload, document retention and malware-scanning safeguards are not sufficiently defined for production file handling.
8. Backup encryption, retention, point-in-time recovery and restore testing are not implemented or documented.
9. Monitoring, alerting, dependency scanning and incident-response automation are not established.

## 5. Proposed permission approval document

The owner must approve exact identifiers before any activation. Recommended defaults are conservative and do not grant cross-domain authority.

### 5.1 Finance permissions

| Identifier | Recommended role grant | Segregation restriction |
|---|---|---|
| `finance:read` | Finance Officer, authorized Treasurer, Auditor where approved | Read-only; no journal mutation |
| `finance:configure` | Organization Administrator or approved Finance Administrator | Require independent review for periods and settings |
| `contributions:create` | Finance Officer, authorized recorder | Recorded actor cannot verify own contribution |
| `contributions:verify` | Independent finance verifier or Treasurer | Cannot verify own submission |
| `income:create` | Finance Officer or authorized recorder | Independent verification where policy requires |
| `expenses:create` | Authorized expense recorder | Payment and execution remain separate |
| `payments:request` | Authorized staff or Finance Officer | Cannot approve own request |
| `approvals:read` | Assigned approvers and authorized finance readers | Assignment scope remains server-side |
| `approvals:decide` | Assigned independent approver | Requester cannot decide; active membership required |
| `payments:execute` | Independent executor | Cannot execute as requester or approver |
| `accounting:read` | Finance Officer, Treasurer and authorized report reader | Sensitive member detail remains scoped |
| `accounting:post` | Restricted accountant role only | Manual lines require independent approval; recommendation: defer |
| `finance:adjust` | Authorized accountant and independent approver | No unilateral posted adjustment |
| `finance:reverse` | Finance Administrator plus independent approval | Original remains immutable |
| `finance:reconcile` | Reconciliation preparer | Cannot certify own reconciliation |
| `finance:reconcile:approve` | Independent reviewer | Variance threshold and reason required |
| `financial-periods:close` | Independent period closer | Close checklist and reopening approval |
| `reports:finance:read` | Finance Officer, Treasurer, authorized governance reader | Report scope should exclude raw personal details |
| `reports:finance:export` | Authorized report exporter | Audit export and document expiry required |
| `receipts:issue` | Authorized receipt issuer | Idempotency and append-only receipt history |

Recommended default: inactive. Do not grant all permissions to a single role as a convenience; enforce record and assignment-level segregation.

### 5.2 Governance permissions

The proposed governance permissions are listed in `CBO_GOVERNANCE_POLICIES.md`. Recommended defaults:

- `governance:read`: authorized members and officials.
- `governance:update`: governance administrator only; never grants RBAC permission assignment.
- `leadership:propose`: proposer role; cannot approve own proposal.
- `leadership:approve`: governance authority distinct from proposer.
- `terms:manage`: governance administrator.
- Meeting, motion, voting and minute permissions: assigned meeting roles and eligible participants.
- Action assignment/update/verification: actor, assignee and independent verifier roles.

Recommended default: inactive until exact role grants, constitutional boundaries and legal review are approved.

## 6. Resolved integration defects

- Added an explicit finance route and frontend workspace.
- Added finance model/FK and migration corrections for tenant-scoped recorder/verifier relationships.
- Corrected migration constraint and dependency ordering for upgrade/downgrade.
- Added forced RLS and record immutability coverage for finance tables.
- Added idempotency key generation and finance frontend submission guards.
- Added permission-gated finance UI states.
- Added Compose cookie/environment controls.
- Added Playwright desktop/mobile smoke setup and corrected stale-server reuse risk.

## 7. Operational readiness

### 7.1 Environment and deployment

- `.env.example` and `ENVIRONMENT.md` cover required application, PostgreSQL and Redis variables.
- Docker Compose validates successfully.
- Backend and frontend services bind locally in the development configuration.
- Production must set:
  - `APP_ENVIRONMENT=production`
  - non-empty `APP_SECRET`
  - `SESSION_COOKIE_SECURE=true`
  - explicit CORS origins
  - explicit trusted hosts
  - secure unique PostgreSQL and Redis secrets

### 7.2 Database operations

- Alembic upgrade to `e59714deb7c4` and downgrade to base pass.
- PostgreSQL migration, RLS and immutability tests pass.
- Required before release:
  - Define backup schedule and encryption
  - Test restore from an isolated environment
  - Test migration rollback and forward upgrade against production-like data
  - Document retention and tenant-closure procedures

### 7.3 CI and observability

CI should run backend PostgreSQL tests, frontend tests, TypeScript, Ruff, Mypy, production build, Alembic checks and Playwright. Deployment monitoring must include:

- API health and readiness
- PostgreSQL availability and replication
- Redis availability
- Migration status
- Error rates and audit failures
- Login and authorization failure trends
- Disk, memory and backup alerts

## 8. Test results

### 8.1 Backend

- Default backend suite: `18 passed, 23 skipped`
- PostgreSQL-enabled backend suite: `41 passed`
- PostgreSQL database suite: `7 passed`
- Ruff: passed
- Mypy: passed, `59` source files checked
- Alembic: head is `e59714deb7c4`; current and upgrade/downgrade validated

The 23 default skips are all environment-gated `OPENKUNDI_RUN_POSTGRES_TESTS=1` tests across auth, organization, authorization, database, governance and notification domains. They passed in the PostgreSQL-enabled run.

### 8.2 Frontend

- Vitest: `22 passed`
- TypeScript: passed
- Production build: passed
- Playwright:
  - Desktop login smoke: passed
  - Desktop unauthenticated finance state: passed
  - Desktop project intentionally skip: mobile-only test
  - Mobile login smoke: passed
  - Mobile unauthenticated finance state: passed
  - Mobile navigation: passed

### 8.3 Configuration

- Docker Compose validation: passed
- FastAPI OpenAPI generation: `93` paths and `63` schemas
- `git diff --check`: passed

## 9. Known limitations

- No complete browser workflow is implemented for login plus real organization selection and financial mutations in Playwright.
- Real banking/payment execution is intentionally not implemented.
- No manual journal posting, opening-balance import or accrual posting is enabled.
- No approved balance-sheet, statutory report or tax/legal certification is claimed.
- Partial payments, recurring contributions and penalties remain deferred.
- Notification read-state mutation is not implemented.
- Account registration creates only pending-verification accounts; email verification and recorded policy acceptance are not implemented, so registered accounts cannot proceed to sign-in or workspace onboarding.
- Member, finance and governance data exports remain incomplete.
- No backup, restore or disaster-recovery drill has been executed.
- Playwright currently uses a local Chrome executable and is environment-specific.

## 10. Outstanding owner approvals

1. Finance permission identifiers and role grants.
2. Governance permission identifiers and role grants.
3. Accounting basis and recognition rules.
4. Approval thresholds, stages and self-approval exclusions.
5. Opening-balance and period-close/reopen authority.
6. Receipt numbering and legal/document requirements.
7. Reconciliation matching and variance thresholds.
8. Currency, rounding and exchange-rate policy.
9. Governance secret-ballot and proxy confidentiality policies.
10. Financial and audit retention periods.

## 11. Release decision

OpenKundi is not declared production-ready.

Approve for controlled organizational testing if the approved test environment has:

- A dedicated PostgreSQL test database
- Test-only credentials and secrets
- No real financial or personal records
- Explicit permission configuration review
- Active tenant and CSRF controls
- A rollback plan

Do not move to production release until critical permissions, backup/recovery, production secrets, monitoring and unresolved financial/legal policy approvals are completed.

Controlled CBO pilot preparation is documented in [CBO_PILOT_PLAN.md](./CBO_PILOT_PLAN.md). The pilot is test-only and does not authorize production onboarding or permission activation.
