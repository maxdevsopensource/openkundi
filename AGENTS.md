# OpenKundi — AI Development Instructions

## 1. Project Identity

You are assisting with OpenKundi, an independent open-source Community Organization Management Platform.

OpenKundi initially targets Kenyan Community-Based Organizations (CBOs), with a long-term goal of supporting organizations globally.

The platform must be secure, reliable, accessible, responsive, maintainable and suitable for real organizational operations.

Do not treat OpenKundi as a tutorial, throwaway prototype or temporary demo.

## 2. Development Authority

The approved project documentation is the source of truth.

Before implementing a feature:

1. Read the relevant product requirements.
2. Read the approved architecture.
3. Check existing implementation patterns.
4. Identify dependencies and affected modules.
5. Explain any conflicts between a requested change and approved decisions.
6. Do not silently change approved architecture or requirements.

The human project owner makes final decisions.

Never independently redefine the product, remove approved functionality or introduce major dependencies.

## 3. Development Workflow

The preferred implementation workflow is:

**Frontend → API Contract → Backend → Database → Integration → Testing → Documentation.**

Follow these stages for each feature.

### Stage A: Frontend

- Understand the user's workflow.
- Design the page and component structure.
- Establish loading, success, empty, error and permission-denied states.
- Validate form inputs on the client for usability.
- Make the interface responsive.
- Use realistic mock data only when the backend is not ready.
- Clearly separate mock data from real API integration.
- Never represent mock operations as successful real transactions.

### Stage B: API Contract

Before connecting the interface to the backend:

- Define endpoint paths and HTTP methods.
- Define request and response schemas.
- Define validation rules.
- Define authentication and permission requirements.
- Define pagination, filtering and sorting where needed.
- Define error responses.
- Define organization-scoping requirements.

The frontend and backend must agree on the contract.

### Stage C: Backend

- Implement the agreed API using FastAPI.
- Validate all incoming data.
- Enforce authentication and authorization server-side.
- Apply organization-level access controls.
- Keep business logic outside route handlers where appropriate.
- Use consistent error handling.
- Add appropriate automated tests.

### Stage D: Database

- Implement the approved database design using PostgreSQL.
- Use SQLAlchemy for ORM operations.
- Use Alembic for schema migrations.
- Apply appropriate constraints, indexes and relationships.
- Preserve tenant isolation.
- Use transactions for operations requiring atomicity.
- Protect financial and audit records from unauthorized modification.

Although database implementation follows the frontend and backend stages, database entities, relationships and constraints must be designed and reviewed before implementation.

### Stage E: Integration and Testing

- Connect the frontend to real API endpoints.
- Test successful and unsuccessful operations.
- Test permissions and organization isolation.
- Test validation and error handling.
- Test responsive behaviour.
- Test important workflows end to end.

### Stage F: Documentation

Update all affected documentation before considering the feature complete.

## 4. Technology Stack

Use the approved stack:

Frontend:
- Next.js
- TypeScript
- React
- Responsive web design
- Progressive Web App capabilities

Backend:
- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

Database:
- PostgreSQL

Background processing:
- Celery
- Redis

Infrastructure:
- Docker Engine
- Docker Compose

Testing:
- Pytest
- HTTPX
- Vitest
- React Testing Library
- Playwright

Do not replace these technologies without explicit approval.

Do not assume a library is installed. Inspect the project before using it.

## 5. Frontend Standards

- Use TypeScript with strict type checking.
- Prefer reusable, focused components.
- Separate presentation from business logic.
- Avoid unnecessarily large components.
- Use clear naming conventions.
- Use accessible semantic HTML.
- Support keyboard navigation.
- Provide visible focus states.
- Use consistent design tokens.
- Build mobile-first and responsive interfaces.
- Support light and dark themes.
- Keep light mode as the default.
- Provide useful loading, empty, error and success states.
- Avoid hardcoded API URLs and secrets.
- Avoid unnecessary dependencies and excessive client-side state.

Do not build interfaces that only look functional. All important actions must have a defined behaviour.

## 6. Backend Standards

- Use clear separation between routers, schemas, services and persistence layers.
- Use Pydantic schemas for request and response validation.
- Use SQLAlchemy for database access.
- Use Alembic migrations for schema changes.
- Apply authentication and authorization to protected endpoints.
- Use appropriate HTTP status codes.
- Avoid leaking internal exceptions or sensitive data.
- Use transactions for related database operations.
- Design background jobs to be retry-safe and idempotent where necessary.
- Never trust client-provided organization identifiers.

## 7. Database and Multi-Tenancy

OpenKundi supports multiple organizations.

- Users may belong to multiple organizations.
- A CBO member does not necessarily need a login account.
- Every tenant-owned record must have appropriate organization scoping.
- Validate organization membership and permissions on the server.
- Never rely on frontend checks as authorization.
- Use database constraints to protect important relationships.
- Consider PostgreSQL Row-Level Security where appropriate.
- Prevent cross-organization data leakage.

## 8. Financial Integrity

Financial records require strict controls.

- Use double-entry accounting internally.
- Posted journal entries must balance.
- Generate accounting entries through validated backend business logic.
- Do not silently edit or delete posted transactions.
- Use reversals and adjustments for corrections.
- Separate payment requests, approvals and execution.
- Enforce segregation of duties.
- Prevent users from approving their own requests where prohibited.
- Preserve audit history.

Financial integrity must never be sacrificed for convenience.

## 9. Security

Always prioritize:

- Secure authentication.
- Server-side authorization.
- CSRF protection for cookie-authenticated state-changing requests.
- Secure HTTP-only cookies.
- Short-lived API credentials and refresh rotation where applicable.
- Input validation.
- Output encoding.
- SQL injection prevention.
- XSS protection.
- Rate limiting where appropriate.
- Secure file uploads.
- Private document storage.
- Secret management.
- Tenant isolation.
- Audit logging.

Never commit API keys, passwords, access tokens or production secrets.

Never use real personal or financial records in development fixtures.

## 10. Code Quality

Write code that is:

- Clean.
- Readable.
- Reusable.
- Modular.
- Testable.
- Secure.
- Maintainable.
- Appropriately documented.

Avoid:

- Unnecessary abstractions.
- Duplicate implementations.
- Giant components or functions.
- Dead code.
- Unexplained workarounds.
- Unnecessary dependencies.
- Hardcoded credentials.
- Silent error handling.
- Broad permission checks that bypass authorization.

Do not introduce a dependency without explaining why it is needed.

## 11. Testing Requirements

Every feature must have relevant tests.

Test:

- Normal operation.
- Invalid input.
- Missing authentication.
- Insufficient permissions.
- Cross-organization access attempts.
- Failure conditions.
- Important edge cases.

Protect financial workflows and tenant isolation with dedicated tests.

The approved target for automated coverage of core backend business logic is 80%.

## 12. Documentation Is Mandatory

Documentation must evolve with the implementation.

Whenever a change affects a documented requirement, update the relevant document in the same task.

Examples:

- UI or user workflow change → UI/UX and system workflow documentation.
- New feature → Product requirements and roadmap.
- API change → API architecture documentation.
- Database change → Database design documentation.
- Permission change → Roles and permissions documentation.
- Security change → Security architecture and SECURITY.md.
- Deployment change → Deployment strategy and INSTALLATION.md.
- Environment variable change → ENVIRONMENT.md.
- Release change → CHANGELOG.md.

Never knowingly leave documentation inconsistent with the implementation.

Do not claim that a document was updated unless it was actually modified.

## 13. AI Working Rules

Before making changes:

1. Inspect the relevant files.
2. Understand the existing implementation.
3. Identify the exact task.
4. Explain the proposed approach.
5. Identify files expected to change.
6. Identify tests and documentation affected.

Do not rewrite unrelated files.

Do not overwrite existing working functionality without justification.

Do not fabricate test results.

Do not claim a command succeeded unless it was executed and verified.

Do not perform destructive operations without explicit approval.

If requirements are ambiguous, ask one focused question rather than inventing important business rules.

## 14. Completion Report

At the end of every implementation task, report:

1. What was implemented.
2. Files created or modified.
3. Tests executed and their actual results.
4. Security considerations.
5. Documentation updated.
6. Known limitations or outstanding issues.
7. Recommended next task.

Do not automatically begin the next major feature without the project owner's direction.

## 15. Current Project Status

The initial design documentation has been approved.

The supporting documentation and AI development instructions are being prepared.

Do not assume the application has already been initialized.

Do not begin application implementation until the project owner explicitly authorizes development.

**OpenKundi development must remain documentation-driven, frontend-first and security-conscious.**