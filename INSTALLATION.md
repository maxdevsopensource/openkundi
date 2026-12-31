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

The development server runs at `http://127.0.0.1:3000`.

The frontend uses the same-origin `/api/v1` prefix by default. When running Next.js
and FastAPI separately, copy `frontend/.env.example` to `frontend/.env.local` and
set `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001/api/v1` before starting Next.js.
This public URL is not a secret. The API must allow the frontend origin and browser
credentials; session cookies remain HTTP-only and mutating requests use the CSRF cookie.

Frontend checks:

```bash
pnpm typecheck
pnpm test
pnpm build
```

The login and password-recovery forms, organization selection, workspace permissions,
governance records and notification listing use the FastAPI API. Registration submits
to the existing endpoint and creates only a pending-verification account; email
verification and recorded policy acceptance are not implemented, so registration
does not grant a session or workspace access. Governance screens only show records
returned by the API; currently unsupported record histories and notification
read-state controls are not simulated.

The existing `compose.yaml` provides PostgreSQL and Redis infrastructure. See `.env.example` for the required local variables; provide actual local values in `.env` before starting services.

## Backend development

The FastAPI foundation is under `backend/`. Install and run it with:

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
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

### Local development dashboard access

The development bootstrap is opt-in and creates one clearly labeled synthetic fixture:

- Account: `SYNTH DEV Developer Fixture` (`developer@dev.openkundi.test`)
- Workspace: `SYNTH DEV Local CBO Workspace`

To enable it locally:

1. In the root `.env`, set `APP_ENVIRONMENT=development`, `DEV_DASHBOARD_BOOTSTRAP_ENABLED=true`, and `DEV_DASHBOARD_BOOTSTRAP_PASSWORD` to a local-only password meeting `PASSWORD_MIN_LENGTH`.
2. Set `CORS_ALLOWED_ORIGINS` to include the frontend origin. For this setup, open the frontend at `http://127.0.0.1:3000` and allow `http://127.0.0.1:3000`.
3. In `frontend/.env.local`, set `NEXT_PUBLIC_DEV_DASHBOARD_BOOTSTRAP_ENABLED=true`. Keep the API URL pointed at the local backend.
4. Restart the backend and frontend, open the login page, and choose **Open local development workspace**. The app establishes a normal cookie-backed session and sends you to the organization chooser; select the `SYNTH DEV` workspace.

The bootstrap does not create email-verification or policy-consent records. Only this synthetic account is marked active, solely for local dashboard development; registration and login rules for all other accounts remain unchanged.

To disable access, set the backend flag and frontend UI flag to `false`, then restart both processes. The backend rejects new bootstraps and existing sessions for the synthetic account. The fixture data remains in the local database and is never automatically deleted.

## Database migrations

The SQLAlchemy models are registered from `backend/app/models`. Create and apply migrations from the backend directory:

```bash
cd backend
uv run alembic revision --autogenerate -m "describe schema change"
uv run alembic upgrade head
```

For a PostgreSQL test database:

```bash
OPENKUNDI_TEST_POSTGRES_DB=openkundi_test_isolated \
OPENKUNDI_RUN_POSTGRES_TESTS=1 \
uv run pytest tests/ -v --tb=short
```

PostgreSQL tests default to `127.0.0.1:5433` and the local `openkundi_test`
role/database. Override the dedicated test connection with
`OPENKUNDI_TEST_POSTGRES_HOST`, `OPENKUNDI_TEST_POSTGRES_PORT`,
`OPENKUNDI_TEST_POSTGRES_DB`, `OPENKUNDI_TEST_POSTGRES_USER`, and
`OPENKUNDI_TEST_POSTGRES_PASSWORD`; these test-only settings do not change the
application's `POSTGRES_*` connection. Create and verify the isolated database
before running the suite. The migration integration test downgrades to base
and upgrades to head, so never point it at a shared, development, or production
database.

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