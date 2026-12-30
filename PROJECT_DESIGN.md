# OpenKundi — Complete Project Design

**Project:** OpenKundi  
**Project type:** Open-source Community Organization Management Platform  
**Document:** Master Project Design  
**Version:** 1.0  
**Date:** 26 December 2026  
**Project status:** Design and documentation phase  
**Initial target market:** Kenya  
**Long-term target market:** Global  

---

# TABLE OF CONTENTS

1. Project Overview
2. Vision, Mission and Objectives
3. Problem Analysis
4. Target Users and Organizations
5. Product Scope and Requirements
6. User Roles and Permissions
7. System Workflows
8. Functional Architecture
9. UI/UX Design
10. Database Design
11. API Architecture
12. Security Architecture
13. Technology Architecture
14. Offline and Synchronization Strategy
15. Testing Strategy
16. Deployment Strategy
17. Development Roadmap
18. Open-source Governance
19. Non-Functional Requirements
20. Architectural Principles
21. Project Documentation Structure
22. Pre-Development Approval Checklist

---

# 1. PROJECT OVERVIEW

## 1.1 Introduction

OpenKundi is an open-source, web-based Community Organization Management Platform designed to help community-based organizations manage their operations, membership, finances, projects, meetings, documents and organizational records.

The platform aims to replace disconnected manual processes with an organized digital management environment.

OpenKundi will initially focus on Community-Based Organizations (CBOs) in Kenya while maintaining an architecture that can accommodate different types of organizations internationally.

The platform will support organizations of different sizes, structures, technical capabilities and operational requirements.

## 1.2 Product Description

OpenKundi will provide a centralized workspace where an organization can manage its daily operations while maintaining control over its users, records, permissions and organizational policies.

The platform will support:

- Organization registration and configuration.
- User authentication and policy acceptance.
- Membership management.
- Financial management.
- Financial approval workflows.
- Project and program management.
- Meetings and attendance.
- Document management.
- Reporting and exports.
- Organizational branding.
- Automatic audit logging.
- Notifications.
- Configurable roles and permissions.

## 1.3 Project Identity

**Name:** OpenKundi

OpenKundi will maintain its own independent open-source identity, branding, documentation, repository and contributor community.

The platform must not depend on a particular commercial organization or development company.

---

# 2. VISION, MISSION AND OBJECTIVES

## 2.1 Vision

To make reliable, accessible and accountable organizational management software available to community organizations regardless of their size, resources or location.

## 2.2 Mission

To develop and maintain a secure, customizable and extensible open-source platform that simplifies community organization management and strengthens transparency and accountability.

## 2.3 Objectives

1. Digitize organizational membership records.
2. Improve financial transparency and accountability.
3. Provide structured project and program management.
4. Simplify meetings and attendance tracking.
5. Centralize organizational documents.
6. Support configurable governance and approval processes.
7. Provide reliable organizational reports.
8. Improve data security and record traceability.
9. Support both hosted and self-hosted deployments.
10. Encourage community participation and open-source contributions.

## 2.4 Core Principles

- Open source.
- Security by design.
- Organization independence.
- Data ownership.
- Configurability.
- Accessibility.
- Transparency.
- Accountability.
- Modularity.
- Maintainability.
- International adaptability.

---

# 3. PROBLEM ANALYSIS

## 3.1 Existing Challenges

Many community organizations rely on manual registers, notebooks, spreadsheets and disconnected communication channels.

This creates challenges such as:

- Disorganized membership information.
- Difficulty tracking member contributions.
- Limited financial visibility.
- Poor project documentation.
- Inconsistent meeting records.
- Difficult reporting.
- Missing supporting documents.
- Unclear approval responsibilities.
- Weak historical records.
- Limited accountability.

## 3.2 Proposed Solution

OpenKundi will provide a centralized management platform with connected organizational modules.

The platform will maintain a consistent record of organizational activities while ensuring that users can only access information and perform actions permitted by their roles.

## 3.3 Problem Validation

The identified challenges are initial product hypotheses.

Before finalizing all workflows, the project should validate these assumptions through discussions with actual CBO representatives, administrators, finance officers and members.

---

# 4. TARGET USERS AND ORGANIZATIONS

## 4.1 Initial Target Organizations

- Community-Based Organizations.
- Self-help groups.
- Youth organizations.
- Welfare associations.
- Community development groups.
- Local NGOs.
- Community clubs.
- Membership associations.

## 4.2 Future Audience

The architecture should also accommodate organizations outside Kenya.

Examples include international community groups, charities, associations and nonprofit organizations.

## 4.3 User Categories

OpenKundi distinguishes between:

- Members.
- Beneficiaries.
- Volunteers.
- Staff.
- Partners.
- Organization administrators.
- Platform administrators.

These categories represent different organizational relationships.

A beneficiary does not necessarily need to be a member, and a member does not necessarily need an OpenKundi login.

Beneficiary management is planned for a future release.

---

# 5. PRODUCT SCOPE AND REQUIREMENTS

## 5.1 Initial Release Modules

1. Organization management.
2. Authentication and identity management.
3. User invitations and permissions.
4. Membership management.
5. Financial management.
6. Financial approval workflows.
7. Project and program management.
8. Meetings and attendance.
9. Document management.
10. Automatic audit logging.
11. Reports and exports.
12. Organization branding.
13. Policy and code-of-conduct management.
14. Notifications.

## 5.2 Future Modules

- Beneficiary management.
- Member self-service portal.
- SMS notifications.
- M-Pesa integration.
- Bank integrations.
- Advanced budgeting and reconciliation.
- Offline synchronization.
- Mobile applications.
- Advanced analytics.
- Additional localization.
- External accounting integrations.

## 5.3 Functional Requirements

### Organization Management

- Create organization workspaces.
- Configure organization profiles.
- Configure country, currency and timezone.
- Manage organization branding.
- Configure organizational policies.
- Manage organization settings.
- Export organizational information.

### Authentication

- Registration and login.
- Email verification.
- Password recovery.
- Secure sessions.
- Account activation and deactivation.
- Invitation acceptance.
- Policy acceptance.
- Optional multi-factor authentication.

### Membership

- Register members.
- Generate unique membership numbers.
- Manage member profiles.
- Track membership status.
- Maintain membership history.
- Search, filter and export records.

### Finance

- Record income.
- Record member contributions.
- Record donations and grants.
- Manage expenses.
- Manage payment requests.
- Support financial verification.
- Support approval workflows.
- Record payment execution.
- Generate financial reports.
- Support cash and accrual accounting approaches.

### Project Management

- Register projects.
- Define objectives and scope.
- Assign coordinators.
- Manage timelines.
- Configure budgets.
- Record funding sources.
- Manage activities and milestones.
- Track progress.
- Record project expenditure.
- Generate completion reports.

### Meetings
- Schedule meetings.
- Record agendas.
- Manage participants.
- Capture attendance.
- Record minutes.
- Record resolutions.
- Track action items.
- Maintain meeting history.

The approved CBO governance design is documented in `docs/CBO_GOVERNANCE_DESIGN.md`.
It treats governance structures, leadership, meetings, motions, votes, resolutions and actions as configurable workflows.
Governance positions remain separate from administrative RBAC permissions. Quorum and voting rules must be organization-configurable and future legal or constitutional requirements remain pending validation.
The finalized governance policies, state transitions and proposed permission catalogue are documented in `docs/CBO_GOVERNANCE_POLICIES.md`.
The implementation-ready CBO governance technical architecture is documented in `docs/CBO_GOVERNANCE_TECHNICAL_ARCHITECTURE.md`. This architecture is design-only and does not activate proposed governance permissions or modify existing database schemas.

### Documents

- Upload documents.
- Validate file types and sizes.
- Manage document metadata.
- Maintain document versions.
- Support controlled replacement.
- Archive documents.
- Generate organizational documents.
- Export authorized files.

### Reporting

- Membership reports.
- Financial reports.
- Project reports.
- Attendance reports.
- Approval reports.
- Audit reports.
- PDF exports.
- CSV exports.
- Excel exports.
- Authorized bulk document exports.

---

# 6. USER ROLES AND PERMISSIONS

## 6.1 Platform-Level Roles

- Platform Super Administrator.
- Platform Support Administrator.
- Platform Auditor.

Platform-level privileges must remain separate from organization-level permissions.

Platform support access must not automatically grant unrestricted access to organizational financial or personal information.

Exceptional support access must be explicitly authorized, limited in scope and audited.

## 6.2 Organization-Level Role Templates

1. Organization Administrator.
2. Project Coordinator.
3. Finance Officer.
4. General Staff or Volunteer.

These are administrative role templates, not mandatory organizational positions. Chairperson, Secretary, Treasurer, and other offices are governance positions and are managed separately from administrative roles. Auditor access is an explicit, organization-scoped assignment rather than a governance position or a permission-bearing role template.

CBOs can customize operational roles and permissions. Governance positions do not automatically grant administrative permissions.

## 6.3 Role Assignment

- Users may belong to multiple organizations.
- Each organization has independent membership and role assignments.
- Users may hold multiple organizational roles where permitted.
- Roles must not leak between organizations.
- Platform roles and organization roles remain separate.

A user may hold an administrative role and a governance position independently, and organization assignments do not cross tenant boundaries.

## 6.4 Finance Role Restrictions

A user may hold multiple organizational roles but should be assigned only one finance-related role within the same CBO.

Financial permissions must enforce separation of duties.

The system must prevent a user from approving their own payment request.

Role titles alone must not automatically grant financial approval authority.

## 6.5 Permission Model

OpenKundi will use customizable Role-Based Access Control (RBAC).

Permissions should be specific and action-based. The API contract uses `domain:action` identifiers; permissions for unimplemented modules remain undefined until their API and authorization requirements are approved.

Examples:

- `memberships:read`
- `memberships:invite`
- `roles:assign`

Finance and project permissions are future examples only and are not active in the current catalog.
- `documents.export`
- `audit.view`

Authorization must be enforced by the backend.

---

# 7. SYSTEM WORKFLOWS

## 7.1 Organization Registration

1. User creates an account.
2. User enters organization information.
3. System validates the information.
4. System creates an isolated workspace.
5. Organization settings are configured.
6. Initial administrative permissions are assigned.
7. Organization branding is configured.
8. Policies and organizational rules are configured.
9. Users are invited.
10. Applicable policy acceptance is completed.

## 7.2 Authentication and Policy Acceptance

The authentication and onboarding process must include:

- OpenKundi Terms of Use.
- OpenKundi Privacy Policy.
- CBO rules and regulations.
- CBO Code of Conduct.
- Additional organization-specific policies.

Users must explicitly accept applicable policies before receiving access to the relevant workspace.

The acceptance record must contain:

- User identifier.
- Organization identifier.
- Policy identifier.
- Policy version.
- Acceptance timestamp.
- Acceptance status.

New mandatory policy versions may require renewed acceptance.

## 7.3 Income Recording

OpenKundi supports both direct income recording and an independent verification workflow.

Income sources include:

- Member contributions.
- Donations.
- Grants.
- Fundraising.
- Project funding.
- Other income.

Organizations can configure whether income is recorded directly or submitted for verification.

Recorded income and independently verified income must be distinguishable.

## 7.4 Expense and Payment Management

Payment management separates:

1. Expense planning.
2. Payment request creation.
3. Approval.
4. Payment execution.
5. Financial recording.

An approved request must not automatically be considered paid.

Payment execution must be separately recorded.

Posted transactions cannot be silently edited or deleted. Corrections use controlled adjustments or reversals.

## 7.5 Financial Approval Workflows

OpenKundi supports:

- Fixed-sequence approvals.
- Threshold-based approvals.
- Sequential approval stages.
- Parallel approval stages where configured.

Approval rules are configurable by organization.

Controls include:

- No self-approval.
- Required rejection reasons.
- Approval decision history.
- Approval policy versioning.
- Reapproval after material changes.
- Separation of duties.

Illustrative financial thresholds are not universal rules.

## 7.6 Accounting Approach

OpenKundi supports both:

**Cash basis:** Income and expenses are recognized according to cash receipts and payments.

**Accrual basis:** Income and expenses are recognized according to applicable recognition policies, regardless of when cash is received or paid.

The detailed accounting model must support appropriate accounting records and clearly labelled reports.

## 7.7 Project Activation

Organizations can configure whether project activation requires approval.

- Approval-required activation.
- Direct activation by authorized coordinators.

Project lifecycle:

Draft → Planned → Pending Approval (where required) → Active → On Hold → Completed or Cancelled.

## 7.8 Document Management

Documents support:

- Upload.
- Validation.
- Secure storage.
- Version history.
- Controlled replacement.
- Archiving.
- Authorized downloads.
- Bulk exports.

Previous versions must remain available according to the organization's retention policy.

## 7.9 Automatic Audit Logging

Important system activities generate audit records automatically.

Audit information includes:

- Actor.
- Organization.
- Action.
- Affected record.
- Timestamp.
- Outcome.
- Relevant change information.

Audit records must be protected against ordinary modification or deletion.

## 7.10 Automatic Document Generation

The system should generate:

- Membership registers.
- Meeting attendance sheets.
- Meeting minutes.
- Financial statements.
- Payment vouchers.
- Project reports.
- Completion reports.
- Approval records.

Generated documents should support organization branding, dates and reference numbers.

---

# 8. FUNCTIONAL ARCHITECTURE

## 8.1 Architectural Approach

OpenKundi will initially use a modular monolith.

The backend will be one deployable application with clearly separated modules and service boundaries.

This reduces early operational complexity while allowing future extraction of selected modules into independent services.

## 8.2 Functional Layers

### Layer 1 — User Interfaces

- Public website.
- Authentication interfaces.
- Organization workspace.
- Dashboards.
- Administration interfaces.
- Reporting interfaces.

### Layer 2 — API and Access Control

- API routing.
- Authentication.
- Organization context.
- Authorization.
- Validation.
- Rate limiting.
- Error handling.

### Layer 3 — Business Modules

- Organization management.
- Authentication.
- User and permission management.
- Membership.
- Finance.
- Approval workflows.
- Projects.
- Meetings.
- Documents.
- Policies.
- Reports.
- Audit.

### Layer 4 — Shared Services

- Notifications.
- Document generation.
- File storage.
- Background jobs.
- Export processing.
- Event handling.

### Layer 5 — Persistence and External Services

- PostgreSQL.
- Secure file storage.
- Backup infrastructure.
- Email providers.
- Future payment and external integrations.

## 8.3 Core Modules

1. Platform and organization management.
2. Authentication and identity.
3. User, membership and RBAC management.
4. Membership management.
5. Financial management.
6. Financial approval engine.
7. Project management.
8. Meetings and attendance.
9. Document management.
10. Policy and compliance management.
11. Reporting and analytics.
12. Audit and accountability.
13. Notification management.

## 8.4 Shared Services

- Organization context service.
- Permission service.
- Audit service.
- Document service.
- Notification service.
- Export service.
- Workflow engine.
- Background job service.
- Policy service.

## 8.5 Module Interaction

A project payment workflow must connect:

Project → Finance → Approval Engine → Payment Execution → Project Expenditure → Reports → Audit.

All related operations must preserve data consistency.

---

# 9. UI/UX DESIGN

**Status: Detailed design pending approval.**

## 9.1 Design Philosophy

OpenKundi should be:

- Clean.
- Professional.
- Responsive.
- Accessible.
- Consistent.
- Easy to understand.
- Suitable for users with different technical abilities.

The custom animated OpenKundi loader and full-height right-side notification drawer remain required frontend features.
They must use the project's distinctive visual identity, support accessible motion behavior and communicate real loading or notification state without implying success.

## 9.2 Main Application Pages

- Public landing page.
- Registration and login.
- Password recovery.
- Organization onboarding.
- Policy acceptance.
- Organization dashboard.
- Member directory.
- Member profile.
- Finance dashboard.
- Income and expense records.
- Payment requests.
- Approval dashboard.
- Project directory.
- Project details.
- Meeting calendar.
- Attendance.
- Documents.
- Reports.
- User management.
- Role management.
- Organization settings.
- Audit history.

## 9.3 Navigation

Desktop should support a clear sidebar and main workspace.

Tablet should support collapsible navigation.

Mobile should use compact navigation and touch-friendly interfaces.

## 9.4 Organization Branding

Organizations may upload their own logo.

If no logo is uploaded, the default OpenKundi logo is displayed.

Logo uploads must be validated and permission-controlled.

## 9.5 Accessibility

Target WCAG 2.2 AA where practicable.

Include:

- Keyboard navigation.
- Visible focus indicators.
- Accessible form labels.
- Adequate contrast.
- Semantic headings.
- Useful error messages.

---

# 10. DATABASE DESIGN

**Status: Logical PostgreSQL database architecture documented in `docs/DATABASE_DESIGN.md`; models and migrations pending implementation approval.**

## 10.1 Database Technology

Proposed: PostgreSQL.

## 10.2 Main Data Domains

### Identity

- users
- sessions
- verification_tokens

### Organizations

- organizations
- organization_settings
- organization_memberships

### Permissions

- roles
- permissions
- role_permissions
- membership_roles

### Policies

- policies
- policy_versions
- policy_acceptances

### Membership

- members
- member_status_history
- custom_field_definitions
- custom_field_values

### Finance

- financial_accounts
- income_records
- expense_records
- transactions
- accounting_entries

### Approvals

- approval_workflows
- approval_steps
- approval_assignments
- approval_decisions

### Projects

- projects
- project_budgets
- project_activities
- project_milestones

### Meetings

- meetings
- attendance
- minutes
- resolutions

### Documents

- documents
- document_versions
- document_access_events

### Reporting

- report_definitions
- report_jobs
- export_jobs

### Audit

- audit_events
- audit_checkpoints

### Notifications

- notifications
- notification_preferences

## 10.3 Multi-Tenant Database Design

OpenKundi will use a shared application and database for the initial hosted platform, with logically isolated organization data.

Each organization-owned record must be associated with an organization identifier.

The same architecture must support independent self-hosted deployments.

Database constraints and PostgreSQL Row-Level Security should provide additional protection where appropriate.

## 10.4 Custom Fields

CBOs may define additional fields for supported modules.

Supported field types should include:

- Text.
- Number.
- Date.
- Dropdown.
- Checkbox.
- Other structured types where appropriate.

Custom fields must support validation, permissions and export.

They must not require arbitrary database schema modifications by each organization.

## 10.5 Financial Data Integrity

The detailed accounting architecture must evaluate:

- Chart of accounts.
- Double-entry bookkeeping.
- Journals.
- Accounting periods.
- Receivables and payables.
- Reconciliation.
- Adjustments and reversals.

Cash and accrual reporting must use consistent underlying financial records.

---

# 11. API ARCHITECTURE

**Status: API architecture and contract design documented; detailed implementation pending approval.**

## 11.1 Proposed Technology

FastAPI with REST endpoints.

Base path:

`/api/v1/`

## 11.2 API Groups

- `/auth`
- `/organizations`
- `/memberships`
- `/policies`
- `/members`
- `/finance`
- `/approvals`
- `/projects`
- `/meetings`
- `/documents`
- `/reports`
- `/exports`
- `/audit`
- `/notifications`
- `/settings`

## 11.3 API Standards

- Versioned routes.
- Input and output validation.
- Consistent error formats.
- Authentication and authorization.
- Organization-scoped operations.
- Rate limiting.
- Pagination.
- Filtering.
- Idempotency for retry-sensitive operations.
- OpenAPI documentation.
- No unnecessary internal exception details exposed to clients.

Financial operations must use separate endpoints for request creation, approval and payment execution.

---

# 12. SECURITY ARCHITECTURE

**Status: Detailed threat model pending approval.**

## 12.1 Security Principles

- Least privilege.
- Deny by default.
- Defense in depth.
- Separation of duties.
- Secure defaults.
- Data minimization.
- Backend authorization.
- Auditable operations.

## 12.2 Authentication Security

- Secure password hashing.
- Email verification.
- Password recovery.
- Session revocation.
- Optional MFA.
- Login rate limiting.
- CSRF protection where applicable.
- Secure cookie handling where applicable.

## 12.3 Authorization

Every protected operation must validate:

1. User identity.
2. Account status.
3. Organization membership.
4. Roles.
5. Specific permissions.
6. Record or project scope.
7. Workflow state.

## 12.4 Multi-Tenant Security

- Organization-scoped queries.
- Backend tenant-context enforcement.
- Appropriate database-level controls.
- Organization-aware file access.
- Tenant isolation tests.
- Restricted cross-organization exports.

## 12.5 Financial Security

- No self-approval.
- Controlled approval policies.
- Separate approval and execution.
- Versioned approval rules.
- Reversal instead of silent deletion.
- Audited adjustments.

## 12.6 Document Security

- File type validation.
- File size limits.
- Safe storage names.
- Upload scanning where available.
- Restricted file downloads.
- Protection against path traversal.
- Non-public storage by default.

## 12.7 Open-Source Integrity

The official project should use:

- Protected default branches.
- Pull-request reviews.
- Automated checks.
- Dependency scanning.
- Versioned releases.
- Signed releases where practical.
- Security reporting.
- Documented upgrades.

Open source does not prevent a self-hosting operator from modifying their own installation. OpenKundi will provide secure defaults, integrity verification and clear distinction between official and modified builds.

## 12.8 Privacy

The system must minimize personal data collection and provide appropriate data export, retention and deletion controls.

Deployments must consider applicable privacy laws, including Kenya's Data Protection Act and requirements in other jurisdictions.

---

# 13. TECHNOLOGY ARCHITECTURE

**Status: Proposed stack pending final technical review.**

## 13.1 Proposed Stack

| Component | Technology |
|---|---|
| Frontend | React + TypeScript |
| Build tool | Vite |
| Styling | Tailwind CSS |
| Backend | Python + FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Validation | Pydantic |
| API documentation | OpenAPI |
| Backend tests | Pytest |
| Frontend tests | Vitest |
| Containers | Docker |
| CI/CD | GitHub Actions |
| File storage | S3-compatible object storage |

Dependencies and versions must be evaluated before implementation.

## 13.2 Backend Organization

```text
backend/
├── app/
│   ├── core/
│   ├── api/
│   ├── modules/
│   │   ├── auth/
│   │   ├── organizations/
│   │   ├── users/
│   │   ├── permissions/
│   │   ├── policies/
│   │   ├── members/
│   │   ├── finance/
│   │   ├── approvals/
│   │   ├── projects/
│   │   ├── meetings/
│   │   ├── documents/
│   │   ├── reports/
│   │   ├── audit/
│   │   └── notifications/
│   ├── shared/
│   └── main.py
├── migrations/
├── tests/
├── Dockerfile
└── requirements/
```

## 13.3 Frontend Organization

```text
frontend/
├── src/
│   ├── app/
│   ├── components/
│   ├── layouts/
│   ├── features/
│   ├── services/
│   ├── hooks/
│   ├── types/
│   ├── utilities/
│   └── styles/
├── public/
└── tests/
```

## 13.4 Integration Architecture

Future integrations should use provider adapters.

Examples:

- Email.
- SMS.
- M-Pesa.
- Banks.
- External accounting platforms.
- Identity providers.

The core financial module must not be tightly coupled to one payment provider.

---

# 14. OFFLINE AND SYNCHRONIZATION STRATEGY

**Status: Detailed design pending approval.**

## 14.1 Approach

Initial release: online-first.

The architecture should support future offline operations.

Potential offline features:

- Viewing previously synchronized member records.
- Preparing member registrations.
- Drafting meeting attendance.
- Drafting meeting notes.
- Preparing project updates.

## 14.2 Operations Requiring Online Validation

- Financial approvals.
- Payment execution.
- Role changes.
- Permission changes.
- Organization policy changes.
- Security-sensitive account changes.
- Finalization of sensitive financial transactions.

## 14.3 Synchronization

Future synchronization must track:

- Local identifiers.
- Server identifiers.
- Record versions.
- Pending changes.
- Synchronization status.
- Conflicts.
- Last successful synchronization.

## 14.4 Conflict Resolution

Low-risk fields may use suitable automatic resolution strategies.

Conflicting financial records, approvals and posted transactions must never be silently overwritten.

---

# 15. TESTING STRATEGY

**Status: Detailed test specifications pending approval.**

## 15.1 Testing Types

- Unit tests.
- Integration tests.
- API tests.
- Database tests.
- Frontend tests.
- End-to-end tests.
- Security tests.
- Tenant isolation tests.
- Performance tests.
- Accessibility tests.
- Deployment tests.

## 15.2 Critical Security Tests

Verify that:

- One CBO cannot access another CBO's data.
- Changing an organization identifier cannot bypass tenant isolation.
- Users cannot approve their own payment requests.
- Unauthorized users cannot export protected information.
- Revoked users cannot access protected resources.
- Policy acceptance cannot be bypassed through direct API requests.
- Documents cannot be accessed by guessing URLs.
- Organization administrators cannot grant themselves protected platform privileges.
- Posted financial records cannot be silently altered.
- Audit events cannot be modified through ordinary application endpoints.

## 15.3 Financial Tests

Test:

- Income recording.
- Income verification.
- Expense recording.
- Payment requests.
- Approval thresholds.
- Fixed approval sequences.
- Rejection and resubmission.
- Partial payments.
- Full payments.
- Reversals.
- Adjustments.
- Cash-basis reporting.
- Accrual-basis reporting.
- Concurrent operations.
- Duplicate submissions.

## 15.4 Quality Gates

Contributions must pass relevant automated checks before merging.

These include formatting, linting, type checking, tests, security scanning, migration validation and build verification.

---

# 16. DEPLOYMENT STRATEGY

**Status: Detailed deployment instructions pending approval.**

## 16.1 Hosting Options

OpenKundi must support:

1. Shared cloud hosting.
2. Private cloud hosting.
3. Independent self-hosted installations.
4. Local developer installations.
5. Containerized deployments.

## 16.2 Hosting Decision

**Approved: Support both hosted and self-hosted deployments.**

The initial hosted platform will support multiple isolated organizations.

Independent installations must be configurable without requiring modifications to the source code for ordinary deployment differences.

## 16.3 Deployment Architecture

```text
                 USERS
                   |
                 HTTPS
                   |
             REVERSE PROXY
                   |
           FRONTEND + BACKEND
                   |
       -------------------------
       |           |           |
   PostgreSQL   File Store   Worker
       |           |           |
       -------------------------
                   |
                BACKUPS
```

## 16.4 Docker

Provide:

- Development configuration.
- Production configuration.
- Environment templates.
- Database migrations.
- Health checks.
- Persistent storage.
- Upgrade documentation.

## 16.5 Backups

Support:

- Automated database backups.
- Document backups.
- Encryption.
- Retention policies.
- Restoration procedures.
- Periodic restoration testing.

## 16.6 Maintenance

Provide versioned releases, migration instructions, recovery plans, security updates and operational documentation.

---

# 17. DEVELOPMENT ROADMAP

**Status: Proposed milestones.**

## Phase 1 — Project Foundation

- Repository setup.
- License confirmation.
- Documentation.
- Coding standards.
- Frontend skeleton.
- Backend skeleton.
- Docker.
- CI/CD.

## Phase 2 — Identity and Organization

- Authentication.
- Organization registration.
- Memberships.
- RBAC.
- Invitations.
- Policy acceptance.
- Tenant isolation.

## Phase 3 — Shared Infrastructure

- Audit logging.
- Document storage.
- Branding.
- Notifications.
- Custom fields.

## Phase 4 — Membership

- Member registration.
- Profiles.
- Statuses.
- History.
- Search and exports.

## Phase 5 — Finance

- Income.
- Verification.
- Expenses.
- Accounting foundations.
- Payment requests.
- Approval workflows.

## Phase 6 — Projects

- Project lifecycle.
- Budgets.
- Activities.
- Milestones.
- Expenditure.
- Reporting.

## Phase 7 — Meetings and Documents

- Meetings.
- Attendance.
- Minutes.
- Document versioning.
- Generated documents.

## Phase 8 — Reports and Exports

- Financial reports.
- Membership reports.
- Project reports.
- Audit reports.
- Exports.

## Phase 9 — Quality and Security

- Security testing.
- Tenant isolation testing.
- Performance testing.
- Accessibility review.

## Phase 10 — Public Release

- Installation guides.
- Contributor documentation.
- Demonstration environment.
- Release process.
- Public testing.

## Proposed Release Milestones

| Release | Capability |
|---|---|
| v0.1 | Technical foundation |
| v0.2 | Organization, authentication and permissions |
| v0.3 | Membership and document infrastructure |
| v0.4 | Finance and approvals |
| v0.5 | Project and meeting management |
| v0.6 | Reporting and integrations |
| v0.9 | Release candidate |
| v1.0 | Stable public release |

These are capability milestones rather than fixed calendar commitments.

---

# 18. OPEN-SOURCE GOVERNANCE

**Status: Proposed governance model.**

## 18.1 License

Proposed: MIT License.

The final license must be verified against dependency licensing, assets and project distribution requirements.

## 18.2 Contribution Model

The project should accept contributions involving:

- Bug reports.
- Feature requests.
- Code.
- Documentation.
- Testing.
- Translations.
- Accessibility improvements.
- Security improvements.

## 18.3 Protected Repository

The official repository should use:

- Protected main branch.
- Pull-request reviews.
- Required automated checks.
- Maintainer-controlled releases.
- Security vulnerability reporting.
- Documented contribution standards.
- Versioned architecture decisions.

## 18.4 Contribution Workflow

```text
Issue or Feature Proposal
          |
          v
Technical Discussion
          |
          v
Design Approval
          |
          v
Development Branch
          |
          v
Automated Tests
          |
          v
Code Review
          |
          v
Maintainer Approval
          |
          v
Official Merge
          |
          v
Release Process
```

## 18.5 Required Community Documents

- README.md
- CONTRIBUTING.md
- CODE_OF_CONDUCT.md
- SECURITY.md
- LICENSE
- CHANGELOG.md
- ROADMAP.md

## 18.6 Official Release Integrity

Official releases should have version numbers, release notes, migration information, installation instructions and integrity verification.

Modified installations must not be misrepresented as verified official releases.

---

# 19. NON-FUNCTIONAL REQUIREMENTS

## 19.1 Security

All protected operations must use backend authorization and organization-aware access controls.

## 19.2 Performance

Proposed target: ordinary API operations should respond within 500 milliseconds under a defined representative test load, excluding long-running exports, document generation and external provider delays.

The final benchmark must specify hardware, data volume, concurrency and measurement conditions.

## 19.3 Scalability

The application must support growth in:

- Organizations.
- Users.
- Financial records.
- Projects.
- Documents.
- Audit events.

## 19.4 Availability

Deployment documentation should define monitoring, recovery and backup expectations appropriate to the hosting model.

## 19.5 Accessibility

Target WCAG 2.2 AA where practicable.

## 19.6 Maintainability

Use modular architecture, consistent naming, type validation, automated tests and technical documentation.

## 19.7 Portability

Support containerized deployments and avoid unnecessary dependencies on a single cloud provider.

## 19.8 Data Ownership

Organizations must be able to export their own records in usable formats, subject to appropriate authorization and privacy controls.

---

# 20. ARCHITECTURAL PRINCIPLES

1. Use a modular monolith initially.
2. Separate frontend presentation from backend business rules.
3. Enforce permissions on the backend.
4. Isolate organization data.
5. Preserve financial history.
6. Separate payment approval from execution.
7. Automatically audit important actions.
8. Maintain document versions.
9. Use transactions for related financial operations.
10. Provide configurable organizational policies.
11. Support hosted and self-hosted deployments.
12. Design for future integrations.
13. Keep modules independently organized.
14. Protect security-critical controls.
15. Avoid unnecessary complexity.
16. Maintain clear API contracts.
17. Validate all user-controlled data.
18. Provide reliable data export.
19. Build accessibility into the interface.
20. Document architectural decisions.

---

# 21. PROJECT DOCUMENTATION STRUCTURE

The GitHub repository should maintain the following documentation structure:

```text
OpenKundi/
│
├── README.md
├── PROJECT_DESIGN.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── LICENSE
├── SECURITY.md
├── CHANGELOG.md
├── ROADMAP.md
│
├── docs/
│   ├── 01-project-charter/
│   │   └── project-charter.md
│   │
│   ├── 02-problem-analysis/
│   │   └── problem-analysis.md
│   │
│   ├── 03-product-requirements/
│   │   └── product-requirements.md
│   │
│   ├── 04-roles-permissions/
│   │   ├── roles.md
│   │   ├── permissions.md
│   │   └── approval-governance.md
│   │
│   ├── 05-system-workflows/
│   │   ├── onboarding.md
│   │   ├── authentication.md
│   │   ├── finance-workflows.md
│   │   ├── project-workflows.md
│   │   ├── document-workflows.md
│   │   └── audit-workflows.md
│   │
│   ├── 06-functional-architecture/
│   │   ├── architecture-overview.md
│   │   ├── modules.md
│   │   └── module-interactions.md
│   │
│   ├── 07-ui-ux-design/
│   │   ├── design-system.md
│   │   ├── navigation.md
│   │   ├── user-experience.md
│   │   └── responsive-design.md
│   │
│   ├── 08-database-design/
│   │   ├── entity-relationship.md
│   │   ├── database-schema.md
│   │   ├── multi-tenancy.md
│   │   └── data-retention.md
│   │
│   ├── 09-api-architecture/
│   │   ├── api-standards.md
│   │   ├── endpoints.md
│   │   ├── authentication.md
│   │   └── error-handling.md
│   │
│   ├── 10-security-architecture/
│   │   ├── security-model.md
│   │   ├── access-control.md
│   │   ├── data-protection.md
│   │   └── threat-model.md
│   │
│   ├── 11-technology-architecture/
│   │   ├── technology-stack.md
│   │   ├── backend-architecture.md
│   │   ├── frontend-architecture.md
│   │   └── integrations.md
│   │
│   ├── 12-offline-synchronization/
│   │   ├── offline-strategy.md
│   │   └── synchronization-rules.md
│   │
│   ├── 13-testing-strategy/
│   │   ├── testing-standards.md
│   │   ├── test-cases.md
│   │   └── quality-assurance.md
│   │
│   ├── 14-deployment-strategy/
│   │   ├── deployment-options.md
│   │   ├── docker-deployment.md
│   │   ├── backups.md
│   │   └── maintenance.md
│   │
│   ├── 15-development-roadmap/
│   │   ├── milestones.md
│   │   └── release-plan.md
│   │
│   └── 16-open-source-governance/
│       ├── contribution-model.md
│       ├── licensing.md
│       ├── release-governance.md
│       └── community-management.md
│
├── frontend/
├── backend/
├── infrastructure/
└── tests/
```

This structure is a target repository layout. Directories for implementation should be created when development begins.

---

# 22. PRE-DEVELOPMENT APPROVAL CHECKLIST

Before implementation starts, the following documentation must be completed and reviewed.

## Approved Foundation

- Project Charter.
- Problem Analysis.
- Product Requirements.
- User Roles and Permissions.
- System Workflows.
- Functional Architecture.

## Remaining Design Work

- UI/UX wireframes and design system.
- Complete database schema and ER diagram.
- API specification and endpoint contracts.
- Security threat model.
- Technology stack finalization.
- Offline and synchronization specification.
- Testing and acceptance specifications.
- Deployment and backup documentation.
- Development roadmap and release criteria.
- Open-source governance and contribution policies.

## Final Technical Review

The following decisions must receive detailed specifications:

- Financial chart of accounts and double-entry accounting.
- Custom-field validation and permissions.
- Tenant isolation and self-hosted configuration.
- Policy acceptance and renewal rules.
- Cryptographic audit verification.
- Document retention and storage limits.
- Offline data scope and conflict resolution.
- Notification providers.
- Privacy and data retention.
- License and dependency compatibility.

## Development Start Condition

OpenKundi development should begin only after:

1. All 16 design sections have been documented.
2. Required diagrams have been prepared.
3. Critical architectural decisions have been reviewed.
4. Security requirements have been documented.
5. Database and API contracts have been approved.
6. The development roadmap has been agreed upon.
7. The repository governance structure has been established.

---

# DOCUMENT STATUS

**OpenKundi Master Project Design — Version 1.0**

Sections 01–06: Approved design foundation.

Sections 07–18: Preliminary design specifications requiring detailed review and approval.

Sections 19–22: Cross-cutting requirements and project readiness criteria.

**No application implementation is authorized by this document alone.** It serves as the central design reference and must be supplemented by the detailed documentation under `/docs`.

**Project principle: Design it properly. Document it clearly. Review it thoroughly. Then build it.**