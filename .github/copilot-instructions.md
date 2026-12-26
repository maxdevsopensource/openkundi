# OpenKundi — GitHub Copilot Instructions

You are assisting with the development of OpenKundi, an independent open-source CBO management platform.

Before generating or modifying code, read the root `AGENTS.md` file. It contains the shared project rules and is the primary development instruction source.

## Project Context

OpenKundi is designed for community organizations, initially in Kenya, with future global applicability.

Its architecture uses:

- Next.js and TypeScript for the frontend.
- FastAPI and Python for the backend.
- PostgreSQL for persistent data.
- SQLAlchemy and Alembic for database access and migrations.
- Celery and Redis for background processing.
- Docker and Docker Compose for deployment.

## Required Development Order

Follow this feature implementation sequence:

1. Frontend interface and user experience.
2. API contract and request/response schemas.
3. FastAPI backend implementation.
4. PostgreSQL data model and migrations.
5. Frontend/backend integration.
6. Automated testing.
7. Documentation updates.

Database design must still be reviewed before implementation, even though database implementation comes after the frontend and backend stages.

## Code Generation

- Inspect existing files before proposing changes.
- Reuse established project patterns.
- Use strict TypeScript.
- Write modular, reusable components.
- Validate all API input.
- Enforce authorization on the backend.
- Preserve multi-tenant isolation.
- Protect financial integrity.
- Write tests for new business logic.
- Avoid unnecessary dependencies.
- Do not invent API endpoints or database fields without an agreed contract.
- Never use mock data as a substitute for a working production integration.

## Documentation

Documentation is part of every feature.

Update relevant files in README.md, docs/, ROADMAP.md, CHANGELOG.md, SECURITY.md, INSTALLATION.md and ENVIRONMENT.md when the implementation changes their contents or requirements.

Only update documents that are actually affected.

## Collaboration

Work in small, reviewable steps.

Before a significant implementation, explain:

- The planned changes.
- Files affected.
- Dependencies.
- API implications.
- Database implications.
- Security implications.
- Testing approach.

Never silently change approved product requirements or architecture.

Do not claim tests passed unless they were executed.

Do not begin unrelated features automatically.

The project owner has final approval over implementation and architectural changes.

Always follow the root AGENTS.md when instructions appear to conflict.