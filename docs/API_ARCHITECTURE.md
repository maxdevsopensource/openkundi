# OpenKundi API Architecture and Contract

**Status:** Contract design complete; a conservative finance backend foundation is implemented behind inactive proposed finance permissions.

**Authoritative specifications:**

- Architecture and endpoint rules: this document
- Machine-readable contract: [OpenAPI 3.1 specification](./openapi.yaml)

All API paths use `/api/v1/`. This contract does not implement or activate any endpoint.

## 1. API conventions

### 1.1 Transport and representation

- HTTP methods follow REST semantics.
- Request and response bodies use `application/json`.
- File upload and download operations use multipart or signed/download responses and must not use JSON for binary bodies.
- OpenKundi uses plural resource names.
- UUIDs are used for public resource identifiers.
- Timestamps use ISO 8601 UTC strings in the form `YYYY-MM-DDTHH:mm:ssZ`.
- Dates use ISO 8601 `YYYY-MM-DD`.
- Currency amounts use fixed decimal strings rather than floating-point numbers.
- Field values, state transitions, and identifiers are validated server-side.

### 1.2 Organization context

Organization-scoped resources use the organization ID in the path:

```text
/api/v1/organizations/{organizationId}/members
```

Clients must not use an organization ID alone as authorization evidence. Every operation must verify:

1. A valid authenticated account.
2. Account status.
3. Current organization membership.
4. Applicable organization roles and permissions.
5. Record-level scope, when required.
6. Workflow state and business-state restrictions.

Organization switching is represented by session selection plus API access to the selected organization. Organization membership and permission decisions remain server-side.

The explicit organization path parameter is authoritative for cross-organization operations. Active-session organization selection must not bypass path-based tenant scoping.

### 1.3 Response envelope

Successful resource operations use:

```json
{
  "data": {}
}
```

Collection operations use:

```json
{
  "data": [],
  "pagination": {
    "page": 1,
    "page_size": 25,
    "total": 0,
    "total_pages": 0
  }
}
```

### 1.4 HTTP status codes

| Status | Meaning |
|---|---|
| `200 OK` | Operation completed and a response body is returned |
| `201 Created` | Resource created |
| `202 Accepted` | Valid request accepted for asynchronous processing |
| `204 No Content` | Operation completed without a response body |
| `400 Bad Request` | Request cannot be processed due to malformed or unsupported input |
| `401 Unauthorized` | Missing or invalid authentication |
| `403 Forbidden` | Authenticated user lacks permission or organization membership |
| `404 Not Found` | Resource or tenant context cannot be found for the caller |
| `409 Conflict` | State, version, uniqueness, or workflow conflict |
| `422 Unprocessable Entity` | Valid JSON with one or more semantic validation failures |
| `429 Too Many Requests` | Request or login rate limit exceeded |
| `500 Internal Server Error` | Unexpected server failure |

Unauthorized organization access must not reveal whether an organization exists. Use `404 Not Found` or `403 Forbidden` consistently according to the security model approved during implementation.

### 1.5 Error envelope

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "One or more fields are invalid.",
    "request_id": "uuid",
    "details": [
      {
        "field": "email",
        "code": "INVALID_FORMAT",
        "message": "Enter a valid email address."
      }
    ]
  }
}
```

Standard error codes:

- `VALIDATION_ERROR`
- `UNAUTHENTICATED`
- `FORBIDDEN`
- `NOT_FOUND`
- `CONFLICT`
- `STATE_CONFLICT`
- `VERSION_CONFLICT`
- `IDEMPOTENCY_CONFLICT`
- `RATE_LIMITED`
- `INTERNAL_ERROR`

Validation details are optional. Internal exception text must never be returned.

## 2. Pagination, filtering, sorting, and search

Collection endpoints support:

| Parameter | Default | Meaning |
|---|---:|---|
| `page` | `1` | 1-based page number |
| `page_size` | `25` | Items per page; maximum defined per endpoint |
| `sort` | endpoint default | Comma-separated fields, prefix `-` for descending |
| `search` | none | Case-insensitive approved search text |

Endpoint-specific filters must be documented alongside the endpoint and applied only within the organization tenant boundary.

## 3. Authentication and sessions

### 3.1 Browser authentication

Browser clients use secure, HTTP-only, SameSite cookies.

- Cookies must not contain direct application identity or role data.
- Access credentials must be short-lived.
- Refresh credentials rotate on use.
- Logout revokes the current session.
- Session retrieval returns the account, session status, applicable policy state, and organization memberships.
- Password changes invalidate or reauthenticate other sessions according to the approved security policy.

Exact cookie names, token lifetimes, and refresh behavior are unresolved implementation details and must be approved before backend implementation.

### 3.2 External clients

External clients may use short-lived credentials and refresh-token rotation where supported. Refresh endpoints must rotate credentials and revoke reuse.

The contract does not authorize API keys for normal organizational operations. API keys, service accounts, and machine identities require a separate security design.

### 3.3 State-changing protection

Browser cookie-authenticated state-changing requests use a session-bound double-submit token. The frontend submits the readable CSRF cookie as `X-CSRF-Token`; the server compares both values and validates the token hash stored on the current session. State-changing organization and authorization routes depend on the session/CSRF validator. External bearer-token requests do not use browser CSRF cookies.

### 3.4 Authentication endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/development/bootstrap` | Development-only bootstrap of the fixed synthetic developer account/workspace and a normal browser session |
| `POST` | `/auth/login` | Create a browser session or external credential session |
| `POST` | `/auth/logout` | Revoke the current session |
| `GET` | `/auth/session` | Retrieve current session and account context |
| `POST` | `/auth/password-recovery` | Initiate password recovery |
| `POST` | `/auth/password-recovery/confirm` | Complete password recovery using a validated reset token |
| `POST` | `/auth/password/change` | Change the current password |
| `POST` | `/auth/sessions/revoke-all` | Revoke all sessions except or including the current session, depending on approved policy |
| `POST` | `/auth/verification/resend` | Resend account verification |
| `POST` | `/auth/verification/confirm` | Confirm account verification |
| `POST` | `/auth/mfa/challenge` | Start an MFA challenge, when enabled |
| `POST` | `/auth/mfa/verify` | Verify an MFA challenge, when enabled |
| `POST` | `/auth/policy-acceptances` | Record acceptance of applicable policies |

Email verification, policy acceptance, account activation, and organization membership may be independent prerequisites. A session must not imply workspace authorization.

The development bootstrap is available only with an explicit backend flag in `APP_ENVIRONMENT=development`, a loopback client, and an allowed browser `Origin`. Configuration validation rejects the flag in `test`, `staging`, and `production`. It creates only clearly named synthetic fixtures, does not create verification or consent records, and establishes the session through the normal authentication/session service.

## 4. Authorization contract

Every protected operation must enforce:

- Authentication and account state.
- Organization membership.
- Organization role assignments.
- Specific permission grants.
- Record, project, document, or workflow scope.
- Segregation-of-duties restrictions.

Frontend role labels are presentation-only. The backend is the sole authorization authority.

Organization permissions use the `domain:action` form. Permission names are contract identifiers, not role names. The active catalog is limited to the currently implemented membership, role-administration, and audit-read operations; permissions for unimplemented business modules are not seeded.

The initial Organization Administrator system role receives the active catalog entries required for organization membership and role administration. System role templates are immutable. Custom roles can receive only permissions already held by the actor changing the role, so custom roles cannot exceed the actor's authority.

## 5. Idempotency

Endpoints that may create duplicate financial or operational records must accept `Idempotency-Key`.

The request must include:

```http
Idempotency-Key: <opaque-uuid>
```

The same key and payload must return the original result. A reused key with a different payload must return `409 IDEMPOTENCY_CONFLICT`. Keys, storage duration, and automatic cleanup are unresolved implementation decisions.

Required idempotency scope includes:

- Organization creation.
- Payment and contribution recording.
- Payment request creation.
- Approval decisions.
- Payment execution recording.
- Journal posting.
- Reversal and adjustment creation.
- Document upload replacement or archival actions.
- Report export jobs.

## 6. Endpoint inventory

### 6.1 Accounts and profiles

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/me` | Current account profile | Authenticated |
| `PATCH` | `/me` | Update own permitted profile fields | Authenticated |
| `GET` | `/me/organizations` | Organizations available to the current user | Authenticated |
| `POST` | `/me/organizations/{organizationId}/select` | Select an active organization session context | Membership required |

### 6.2 Organizations, onboarding, settings, and policies

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `POST` | `/organizations` | Register an organization workspace | Authenticated; idempotency required |
| `GET` | `/organizations` | List organizations accessible to the caller | Authenticated |
| `GET` | `/organizations/{organizationId}` | Get organization profile | Organization membership |
| `PATCH` | `/organizations/{organizationId}` | Update profile and approved settings | `organization:update` |
| `GET` | `/organizations/{organizationId}/settings` | Get organization settings | `settings:read` |
| `PATCH` | `/organizations/{organizationId}/settings` | Update organization settings | `settings:update` |
| `GET` | `/organizations/{organizationId}/branding` | Get organization branding metadata | Organization membership |
| `PUT` | `/organizations/{organizationId}/branding` | Replace branding metadata | `branding:update` |
| `GET` | `/organizations/{organizationId}/policies` | List policies and versions | `policies:read` |
| `POST` | `/organizations/{organizationId}/policies` | Create a policy version | `policies:update` |
| `POST` | `/organizations/{organizationId}/policies/{policyId}/publish` | Publish a new mandatory or optional policy | `policies:update` |
| `GET` | `/organizations/{organizationId}/onboarding` | Get onboarding status | Organization membership |
| `PATCH` | `/organizations/{organizationId}/onboarding` | Complete or update approved onboarding fields | Organization administrator |

The endpoint inventory is the approved architecture target, not a guarantee that every route is implemented. The current account settings use the authentication session, password-change, and session-revocation routes; `/me` profile CRUD is not implemented. The organization profile route is read-only, while the generic organization settings, profile update, and branding routes above remain planned. Implemented membership/RBAC and finance settings routes are separately permission-gated. No application-settings route currently exists.

### 6.3 Membership, invitations, roles, and permissions

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/memberships` | List user membership records | `memberships:read` |
| `POST` | `/organizations/{organizationId}/memberships/invitations` | Invite a user | `memberships:invite` |
| `POST` | `/organizations/{organizationId}/memberships/invitations/{invitationId}/accept` | Accept an invitation | Invited account |
| `POST` | `/organizations/{organizationId}/memberships/invitations/{invitationId}/revoke` | Revoke an invitation | `memberships:invite` |
| `PATCH` | `/organizations/{organizationId}/memberships/{membershipId}` | Change status or membership metadata | `memberships:update` |
| `DELETE` | `/organizations/{organizationId}/memberships/{membershipId}` | Remove a membership | `memberships:update` |
| `GET` | `/organizations/{organizationId}/roles` | List role templates and custom roles | `roles:read` |
| `POST` | `/organizations/{organizationId}/roles` | Create a custom role | `roles:update` |
| `PATCH` | `/organizations/{organizationId}/roles/{roleId}` | Update a custom role | `roles:update` |
| `PUT` | `/organizations/{organizationId}/roles/{roleId}/permissions` | Replace a custom role's permission grants | `roles:update` |
| `PUT` | `/organizations/{organizationId}/memberships/{membershipId}/roles` | Replace membership role assignments | `roles:assign` |
| `GET` | `/organizations/{organizationId}/memberships/{membershipId}/permissions` | View a member's effective permissions | `roles:read` |
| `GET` | `/organizations/{organizationId}/permissions` | List the caller's effective permissions | Organization membership |
| `GET` | `/organizations/{organizationId}/permission-catalog` | List the active permission catalog | `roles:read` |
| `GET` | `/organizations/{organizationId}/auditor-assignments` | List organization-scoped auditor assignments | `roles:read` |
| `POST` | `/organizations/{organizationId}/auditor-assignments` | Assign temporary or permanent audit-read access | `roles:assign` and `audit:read` |
| `DELETE` | `/organizations/{organizationId}/auditor-assignments/{assignmentId}` | Revoke auditor access | `roles:assign` and `audit:read` |

Governance positions and leadership assignments remain distinct from administrative RBAC roles. The contract does not hardcode thresholds or required office-holder combinations.

Auditor assignments grant only `audit:read`; they do not establish organization membership or authorize other organization resources. Temporary assignments require an expiry timestamp; permanent assignments have no expiry. Broader auditor access remains unapproved.

### 6.4 CBO members

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/members` | Search, filter, and paginate members | `members:read` |
| `POST` | `/organizations/{organizationId}/members` | Register a member | `members:create` |
| `GET` | `/organizations/{organizationId}/members/{memberId}` | Get member profile | `members:read` |
| `PATCH` | `/organizations/{organizationId}/members/{memberId}` | Update member profile | `members:update` |
| `GET` | `/organizations/{organizationId}/members/{memberId}/history` | Get membership history | `members:read` |
| `POST` | `/organizations/{organizationId}/members/{memberId}/status` | Change membership status | `members:update` |
| `GET` | `/organizations/{organizationId}/members/export` | Start authorized member export | `members:export` |

Member management is distinct from login account management. A CBO member does not require a login account.

### 6.5 Contributions and payments

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/contributions` | List contributions | `finance:read` |
| `POST` | `/organizations/{organizationId}/contributions` | Record or submit a contribution according to organization policy | `contributions:create`; idempotency required |
| `POST` | `/organizations/{organizationId}/contributions/{contributionId}/verify` | Independently verify a submitted contribution | `contributions:verify`; no requester verification |
| `GET` | `/organizations/{organizationId}/payments` | List approved/payment execution records | `finance:read` |
| `GET` | `/organizations/{organizationId}/payments/requests` | List payment requests | `finance:read` |
| `POST` | `/organizations/{organizationId}/payments/requests` | Create a payment request | `payments:request`; idempotency required |
| `PATCH` | `/organizations/{organizationId}/payments/requests/{requestId}` | Correct an unapproved request if permitted | `payments:request` |
| `POST` | `/organizations/{organizationId}/payments/requests/{requestId}/submit` | Submit a draft request for approval | `payments:request`; idempotency required |
| `POST` | `/organizations/{organizationId}/payments/requests/{requestId}/executions` | Record payment execution | `payments:execute`; idempotency required |

Approved requests are not automatically paid. Request, approval, execution, and financial recording remain separate operations.

### 6.6 Finance, accounting, and reversals

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/finance/accounts` | List accounts | `finance:read` |
| `POST` | `/organizations/{organizationId}/finance/accounts` | Create an approved accounting account | `finance:configure` |
| `GET` | `/organizations/{organizationId}/finance/transactions` | List posted and pending financial records | `finance:read` |
| `POST` | `/organizations/{organizationId}/finance/transactions/income` | Record income under configured policy | `income:create`; idempotency required |
| `POST` | `/organizations/{organizationId}/finance/transactions/expense` | Record an authorized expense | `expenses:create`; idempotency required |
| `GET` | `/organizations/{organizationId}/finance/journal-entries` | List journal entries | `accounting:read` |
| `POST` | `/organizations/{organizationId}/finance/journal-entries` | Create a balanced system-generated posting | `accounting:post`; idempotency required |
| `POST` | `/organizations/{organizationId}/finance/transactions/{transactionId}/adjustments` | Create a controlled adjustment | `finance:adjust`; idempotency required |
| `POST` | `/organizations/{organizationId}/finance/transactions/{transactionId}/reversals` | Create a reversal | `finance:reverse`; idempotency required |

The API must not expose silent edit or delete operations for posted transactions or journal entries. Backend logic generates accounting entries and must reject unbalanced postings.

### 6.7 Approvals

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/approvals` | List approval requests | `approvals:read` |
| `GET` | `/organizations/{organizationId}/approvals/{approvalId}` | Get approval request and decision history | `approvals:read` |
| `POST` | `/organizations/{organizationId}/approvals/{approvalId}/decisions` | Approve or reject an approval item | `approvals:decide`; idempotency required |
| `GET` | `/organizations/{organizationId}/approval-policies` | List approval policies | `approval-policies:read` |
| `POST` | `/organizations/{organizationId}/approval-policies` | Configure a policy | `approval-policies:update` |
| `POST` | `/organizations/{organizationId}/approval-policies/{policyId}/publish` | Publish a version | `approval-policies:update` |

Approval rules, sequence, thresholds, parallel stages, and reapproval behavior are organization-configurable. The contract does not define universal financial thresholds.

### 6.8 Programs and activities

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/projects` | List projects | `projects:read` |
| `POST` | `/organizations/{organizationId}/projects` | Create a project | `projects:create` |
| `GET` | `/organizations/{organizationId}/projects/{projectId}` | Get project details | `projects:read` |
| `PATCH` | `/organizations/{organizationId}/projects/{projectId}` | Update a non-closed project | `projects:update` |
| `POST` | `/organizations/{organizationId}/projects/{projectId}/activate` | Request or directly activate based on configuration | `projects:activate` |
| `POST` | `/organizations/{organizationId}/projects/{projectId}/hold` | Place an active project on hold | `projects:update` |
| `POST` | `/organizations/{organizationId}/projects/{projectId}/complete` | Complete a project | `projects:complete` |
| `POST` | `/organizations/{organizationId}/projects/{projectId}/cancel` | Cancel a project | `projects:cancel` |
| `GET` | `/organizations/{organizationId}/projects/{projectId}/activities` | List activities | `projects:read` |
| `POST` | `/organizations/{organizationId}/projects/{projectId}/activities` | Create an activity | `projects:update` |
| `PATCH` | `/organizations/{organizationId}/projects/{projectId}/activities/{activityId}` | Update an activity or milestone | `projects:update` |

### 6.9 Meetings and decisions

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/meetings` | List meetings | `meetings:read` |
| `POST` | `/organizations/{organizationId}/meetings` | Schedule a meeting | `meetings:create` |
| `GET` | `/organizations/{organizationId}/meetings/{meetingId}` | Get meeting details | `meetings:read` |
| `PATCH` | `/organizations/{organizationId}/meetings/{meetingId}` | Update meeting details | `meetings:update` |
| `PUT` | `/organizations/{organizationId}/meetings/{meetingId}/agenda` | Replace meeting agenda | `meetings:update` |
| `PUT` | `/organizations/{organizationId}/meetings/{meetingId}/attendance` | Record attendance | `meetings:attendance:update` |
| `PUT` | `/organizations/{organizationId}/meetings/{meetingId}/minutes` | Submit or update minutes according to workflow | `meetings:minutes:update` |
| `POST` | `/organizations/{organizationId}/meetings/{meetingId}/resolutions` | Record a resolution | `meetings:minutes:update` |
| `POST` | `/organizations/{organizationId}/meetings/{meetingId}/action-items` | Record an action item | `meetings:minutes:update` |

### 6.10 Documents and records

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `POST` | `/organizations/{organizationId}/documents/uploads` | Initiate validated document upload | `documents:create`; idempotency required |
| `POST` | `/organizations/{organizationId}/documents/{documentId}/versions` | Upload an authorized replacement version | `documents:update`; idempotency required |
| `GET` | `/organizations/{organizationId}/documents` | Search documents | `documents:read` |
| `GET` | `/organizations/{organizationId}/documents/{documentId}` | Get document metadata | `documents:read` |
| `GET` | `/organizations/{organizationId}/documents/{documentId}/download` | Start authorized download | `documents:read` |
| `GET` | `/organizations/{organizationId}/documents/{documentId}/versions` | List versions | `documents:read` |
| `POST` | `/organizations/{organizationId}/documents/{documentId}/archive` | Archive a document | `documents:archive` |

Uploads require file type and size validation, private storage, safe names, and restricted download authorization. Maximum size and supported file types are unresolved organization/platform policy decisions.

### 6.11 Reports, analytics, and exports

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/reports/members` | Membership report | `reports:members:read` |
| `GET` | `/organizations/{organizationId}/reports/finance` | Financial report | `reports:finance:read` |
| `GET` | `/organizations/{organizationId}/reports/projects` | Project report | `reports:projects:read` |
| `GET` | `/organizations/{organizationId}/reports/attendance` | Attendance report | `reports:attendance:read` |
| `GET` | `/organizations/{organizationId}/reports/approvals` | Approval report | `reports:approvals:read` |
| `GET` | `/organizations/{organizationId}/reports/audit` | Audit report | `reports:audit:read` |
| `POST` | `/organizations/{organizationId}/exports` | Start authorized export | `exports:create`; idempotency required |
| `GET` | `/organizations/{organizationId}/exports/{exportId}` | Get export status | `exports:read` |
| `GET` | `/organizations/{organizationId}/exports/{exportId}/download` | Download an authorized export | `exports:read` |

Exports may be asynchronous. Generated PDFs, CSVs, Excel files, and bulk document archives must remain tenant-restricted.

### 6.12 Audit and oversight

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/audit-events` | List immutable audit events | `audit:read` |
| `GET` | `/organizations/{organizationId}/audit-events/{auditEventId}` | Get audit event | `audit:read` |

Audit records are not edited or deleted through the API.

### 6.13 Notifications

| Method | Endpoint | Purpose | Auth/permission |
|---|---|---|---|
| `GET` | `/me/notifications` | List notifications across accessible organizations | Authenticated |
| `PATCH` | `/me/notifications/{notificationId}` | Mark a notification read or archived | Owner |
| `POST` | `/me/notifications/read-all` | Mark all accessible notifications read | Owner |

Organization-specific notification settings are managed below `/organizations/{organizationId}/settings`.

### 6.14 Governance and leadership

The approved requirements permit configurable governance structures but do not define a universal leadership-resource schema. Before implementation, one contract must define office-holder, term, and governance-action resources. These resources must not be invented into a universally binding API.

The unresolved contract includes:

- Governance/leadership entity names.
- Appointment and term workflows.
- Term expiry and succession actions.
- Required approvals for leadership changes.

The proposed CBO governance architecture, leadership lifecycle, meetings, quorum, motions, voting, resolutions, actions and permission matrix are documented in `CBO_GOVERNANCE_DESIGN.md`.
That document is design-only. It does not add implemented endpoints or activate proposed permission identifiers.
Detailed proposed endpoint, schema and workflow mappings are documented in `CBO_GOVERNANCE_TECHNICAL_ARCHITECTURE.md`. These paths remain unimplemented until a separate approved contract.

The Block 18 backend implements organization-scoped governance structure, appointment, meeting, agenda, attendance, quorum, motion, ballot, resolution and action routes. Proposed governance permissions remain inactive; existing active membership and role-administration permissions are used conservatively until dedicated identifiers are approved.

## 7. Financial integrity rules

1. Posted transactions cannot be silently edited or deleted.
2. Corrections use reversals and controlled adjustments.
3. Request, approval, execution, and recording are separate operations.
4. Approval decisions must include the policy version and workflow state.
5. A submitter cannot approve their own request.
6. Material edits require reapproval.
7. Journal entries must balance.
8. Accounting entry generation belongs to the backend.
9. Client-supplied account totals or balances must not be authoritative.
10. Financial operations require audit events.

These rules apply independently of an organization's cash/accrual accounting configuration.

## 8. Request schemas

| Schema | Required fields |
|---|---|
| `RegisterRequest` | `email`, `password`, `full_name`, policy acceptances if required |
| `LoginRequest` | `email`, `password` |
| `PasswordRecoveryRequest` | `email` |
| `PasswordRecoveryConfirmRequest` | `reset_token`, `password` |
| `PasswordChangeRequest` | `current_password`, `password` |
| `OrganizationCreateRequest` | `name`, `country_code`, `currency_code`, `timezone` |
| `MemberCreateRequest` | `full_name`, `status`; other fields depend on approved custom fields |
| `ContributionCreateRequest` | `amount`, `currency`, `contribution_type`, `accounting_date` |
| `PaymentRequestCreateRequest` | `amount`, `currency`, `purpose`, `request_date`, optional project/document references |
| `PaymentExecutionRequest` | `executed_at`, `payment_method`, `reference` |
| `JournalEntryCreateRequest` | `accounting_date`, `description`, `lines` |
| `AdjustmentRequest` | `reason`, `new_values` or `lines` according to schema design |
| `ReversalRequest` | `reason`, optional `effective_date` |
| `ApprovalDecisionRequest` | `decision`, optional `reason`, policy/workflow context determined by server |
| `DocumentUploadRequest` | `title`, `file_name`, `media_type`, `size`, optional metadata |
| `ExportCreateRequest` | `format`, `report_type`, filters |

Final field and enum definitions are in the OpenAPI specification and must remain the only authoritative JSON shape.

## 9. Reusable response schemas

- `SuccessData`
- `CollectionData`
- `Pagination`
- `ErrorEnvelope`
- `ErrorDetail`
- `Organization`
- `Membership`
- `Role`
- `Permission`
- `Member`
- `Contribution`
- `PaymentRequest`
- `PaymentExecution`
- `Transaction`
- `JournalEntry`
- `Approval`
- `Project`
- `Activity`
- `Meeting`
- `Document`
- `ReportExport`
- `AuditEvent`
- `Notification`

## 10. Security decisions

- Organization IDs are tenant selectors, not authorization credentials.
- Resources must be queried within organization scope.
- Cross-organization export and file access is denied.
- Personal and financial information is returned only to authorized roles.
- The platform support role requires explicit, audited exceptional access.
- Audit events must be append-only at the application and data levels.
- File downloads use restricted, time-limited access.
- Rate limiting applies to login, recovery, uploads, exports, and other abuse-sensitive endpoints.

## 11. Unresolved decisions

The following items must not be assumed:

- Exact HTTP cookie names and token lifetimes.
- Password policy, password minimum strength, and password-change session behavior.
- Refresh-token family and reuse-restriction implementation.
- Universal approval thresholds or required approval sequences.
- Universal leadership/governance resources.
- Maximum upload size and supported file types.
- Idempotency-key storage duration.
- Data retention and archival periods.
- Exact fixed custom-field schemas.
- Currency and accounting-period behavior beyond organization configuration.
- Whether unauthorized organization access returns `403` or `404`.
- Permission identifiers for unimplemented product domains.
- Whether audit-read access should include additional records or reports beyond audit events.
- Maximum temporary auditor-assignment duration.
- Export format implementation details and signed-download mechanism.
