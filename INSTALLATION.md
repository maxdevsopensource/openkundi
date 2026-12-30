# OpenKundi Installation Guide

This guide describes the current development setup and planned deployment options for OpenKundi.

## Deployment Options

OpenKundi is intended to support:

1. Local development.
2. Docker-based self-hosting.
3. Hosted multi-tenant deployment.
4. Private organizational deployment.

## Prerequisites

The planned development environment includes:

- Ubuntu or another supported Linux distribution.
- Git.
- Node.js LTS.
- pnpm.
- Python managed with uv.
- Docker Engine.
- Docker Compose.
- PostgreSQL.
- Redis.

PostgreSQL and Redis will initially be provided through the Docker development environment where practical.

## Installation

The backend infrastructure and frontend foundation are implemented incrementally. To run the frontend:

```bash
cd frontend
pnpm install
pnpm dev
```

The development server runs at `http://localhost:3000`.

The frontend uses the same-origin `/api/v1` prefix by default. When running Next.js
and FastAPI separately, copy `frontend/.env.example` to `frontend/.env.local` and
set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1` before starting Next.js.
This public URL is not a secret. The API must allow the frontend origin and browser
credentials; session cookies remain HTTP-only and mutating requests use the CSRF cookie.

Frontend checks:

```bash
pnpm typecheck
pnpm test
pnpm build
```

The login and password-recovery forms, organization selection, workspace permissions,
governance records and notification listing use the FastAPI API. Registration remains
an explicit unavailable state until the required account-verification workflow is
connected. Governance screens only show records returned by the API; currently
unsupported record histories and notification read-state controls are not simulated.

The existing `compose.yaml` provides PostgreSQL and Redis infrastructure. See `.env.example` for the required local variables; provide actual local values in `.env` before starting services.

## Backend development

The FastAPI foundation is under `backend/`. Install and run it with:

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend checks:

```bash
uv run pytest -q
uv run ruff check app tests
```

The foundation exposes:

- `GET /api/v1/health/live`
- `GET /api/v1/health/ready`
- Development API documentation at `/docs`

The health readiness endpoint requires PostgreSQL and Redis. Application, database, Redis, and logging settings are managed through environment variables documented in `ENVIRONMENT.md`.

## Database migrations

The SQLAlchemy models are registered from `backend/app/models`. Create and apply migrations from the backend directory:

```bash
cd backend
uv run alembic revision --autogenerate -m "describe schema change"
uv run alembic upgrade head
```

For a PostgreSQL test database:

```bash
OPENKUNDI_RUN_POSTGRES_TESTS=1 uv run pytest -q
```

Tenant operations set PostgreSQL transaction context with:

```text
SET LOCAL app.current_organization_id = '<organization UUID>'
```

The setting must be scoped to the current SQLAlchemy transaction and cleared by transaction completion or connection release.

## Configuration

Refer to ENVIRONMENT.md for configuration requirements.

## Database

OpenKundi uses PostgreSQL as its primary database.

Database migrations will be managed with Alembic.

## Security

Never expose production credentials in source code.

Use secure secrets management and private storage for production configuration.

## Production Deployment

Production instructions will include:

- HTTPS configuration.
- Database security.
- Private file storage.
- Background worker configuration.
- Backup and recovery.
- Logging and monitoring.
- Updates and migration procedures.

## Status

**Status:** Frontend authentication, governance and finance foundation integration are implemented behind active backend authorization. Production deployment remains unavailable until release blockers and pilot exit criteria are completed. Controlled synthetic pilots follow [CBO_PILOT_PLAN.md](docs/CBO_PILOT_PLAN.md).