---
inclusion: always
---

# OpenKundi — Technology and Architecture Standards

## Approved Technology Stack

### Frontend

- Next.js.
- TypeScript.
- React.
- Responsive web application.
- Progressive Web App capabilities.
- IndexedDB for approved offline data.

### Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- Alembic.

### Database

- PostgreSQL.

### Background Processing

- Celery.
- Redis.

### Infrastructure

- Docker Engine.
- Docker Compose.

## Architecture Principles

- Separate frontend, backend and persistence responsibilities.
- Use REST APIs with JSON.
- Version API endpoints under `/api/v1/`.
- Use OpenAPI documentation.
- Validate all incoming requests.
- Keep business logic separate from route handlers.
- Use database transactions for atomic operations.
- Use background workers for suitable asynchronous tasks.

## Authentication

For browser sessions:

- Use secure HTTP-only cookies.
- Configure Secure and SameSite appropriately.
- Protect state-changing requests against CSRF.
- Support session revocation.
- Do not store long-lived authentication credentials in localStorage.

For mobile and external API clients:

- Use short-lived credentials.
- Implement refresh-token rotation and revocation.
- Enforce authorization on every protected operation.

## Multi-Tenant Security

- Organizations are separate security boundaries.
- Users may belong to multiple organizations.
- Organization identifiers in requests are contextual, not proof of authorization.
- Validate organization membership and permissions server-side.
- Scope database queries to the authorized organization.
- Use appropriate database constraints.
- Evaluate PostgreSQL Row-Level Security where appropriate.

## Database Standards

- Use SQLAlchemy for ORM operations.
- Use Alembic for migrations.
- Use PostgreSQL constraints and indexes appropriately.
- Avoid destructive schema changes without migration planning.
- Preserve financial and audit history.
- Use optimistic concurrency where required.

## Financial Integrity

- Implement double-entry accounting internally.
- Every posted journal must balance.
- Generate accounting entries through backend business logic.
- Correct posted transactions through reversals or adjustments.
- Preserve approval and execution separation.
- Enforce segregation of duties.

## API Standards

- Use clear resource-oriented endpoint names.
- Use appropriate HTTP methods and status codes.
- Validate request and response schemas.
- Support pagination and filtering where needed.
- Use consistent error response structures.
- Never expose internal stack traces or sensitive details.
- Enforce permissions at the backend.

## Frontend Standards

- Strict TypeScript.
- Reusable components.
- Semantic HTML.
- Accessible forms and navigation.
- Responsive layouts.
- Consistent design tokens.
- Clear loading and error handling.
- No hardcoded production secrets.
- No fake successful transactions.

## Security

Prioritize:

- Authentication.
- Authorization.
- CSRF protection.
- XSS prevention.
- SQL injection prevention.
- Input validation.
- Rate limiting.
- File upload validation.
- Private file storage.
- Tenant isolation.
- Secure backups.
- Secret management.
- Audit logging.

## Testing

Use the approved testing stack:

- Pytest.
- HTTPX.
- Vitest.
- React Testing Library.
- Playwright.

The target is 80% automated coverage of core backend business logic.

Financial integrity and tenant isolation require dedicated tests.

## Technical Change Control

Do not replace approved technologies without explicit approval.

Inspect installed dependencies and existing project conventions before introducing new packages.

Do not invent infrastructure, endpoints, environment variables or database fields.

Explain architectural changes before implementing them.