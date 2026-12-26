---
inclusion: always
---

# OpenKundi — Development Workflow

## Preferred Development Method

The project owner prefers building features from:

**Frontend → API Contract → Backend → Database → Integration → Testing → Documentation.**

This order must guide feature implementation.

Do not default to a database-first implementation workflow.

However, database structures, relationships, constraints and migration requirements must be designed and reviewed before implementation begins.

## Step 1 — Understand the Feature

Before writing code:

1. Read the feature requirements.
2. Understand the intended user workflow.
3. Identify the affected modules.
4. Inspect existing implementation patterns.
5. Identify permission and security requirements.
6. Identify relevant documentation.

Do not assume requirements that have not been approved.

## Step 2 — Plan the Frontend

Define:

- Page structure.
- Components.
- Navigation.
- Forms.
- Validation.
- Loading states.
- Empty states.
- Error states.
- Success states.
- Responsive behaviour.
- Accessibility requirements.

Present the proposed interface and behaviour before major implementation.

Use mock data only when the real backend is not yet connected.

Mock data must be clearly separated from production API integration.

## Step 3 — Define the API Contract

Before backend integration, agree on:

- Endpoint.
- HTTP method.
- Request schema.
- Response schema.
- Validation rules.
- Authentication requirements.
- Permission requirements.
- Organization scope.
- Error responses.
- Pagination and filtering requirements.

Do not invent endpoint contracts independently on the frontend or backend.

## Step 4 — Implement the Backend

After the contract is agreed:

- Create or update FastAPI routes.
- Add Pydantic schemas.
- Implement business services.
- Apply authentication and authorization.
- Enforce organization-level access.
- Add validation and error handling.
- Add automated tests.

## Step 5 — Implement Database Changes

After the data model has been reviewed:

- Implement SQLAlchemy models.
- Add Alembic migrations.
- Add indexes and constraints.
- Define relationships.
- Enforce organization ownership.
- Use transactions where appropriate.
- Preserve financial and audit integrity.

Never make unreviewed destructive schema changes.

## Step 6 — Integrate

Connect the frontend to the actual backend API.

Remove temporary mock implementations where the real functionality is ready.

Verify:

- Request and response compatibility.
- Authentication.
- Authorization.
- Validation.
- Error handling.
- Loading states.
- Data persistence.

## Step 7 — Test

Run the appropriate tests.

Test both normal and failure conditions.

Pay special attention to:

- Unauthorized access.
- Cross-organization access.
- Invalid data.
- Duplicate submissions.
- Concurrency.
- Financial calculations.
- Approval workflows.
- Offline synchronization.

Never claim a test passed without executing it.

## Step 8 — Update Documentation

Every completed feature must trigger a documentation review.

Update affected documents in the same task.

Examples:

- Requirements change → Product Requirements.
- UI change → UI/UX Design.
- Workflow change → System Workflows.
- Permission change → User Roles and Permissions.
- API change → API Architecture.
- Database change → Database Design.
- Security change → Security Architecture.
- Offline change → Offline and Synchronization.
- Deployment change → Deployment Strategy.
- New feature → ROADMAP.md.
- Release change → CHANGELOG.md.

Do not update unrelated documents merely to create activity.

## Step 9 — Report Completion

Provide:

1. Feature summary.
2. Files created.
3. Files modified.
4. API changes.
5. Database changes.
6. Tests executed and actual results.
7. Documentation updated.
8. Security considerations.
9. Remaining issues.
10. Recommended next step.

## Working Style

- Work in small, reviewable stages.
- Do not rush through multiple major modules.
- Do not overwrite unrelated working code.
- Do not silently change approved requirements.
- Ask for clarification when a major business rule is unclear.
- Wait for the project owner's approval before proceeding to the next major feature.

**The project owner controls the direction and approval of all major implementation decisions.**