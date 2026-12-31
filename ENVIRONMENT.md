# Environment Configuration

This document describes the environment configuration planned for OpenKundi.

Environment variables are used to configure application behaviour without hardcoding environment-specific settings into source code.

## Environment Files

The project will use separate configuration for:

- Local development.
- Automated testing.
- Staging.
- Production.

Example files may include:

- `.env.example`
- `.env.development`
- `.env.test`
- `.env.production` (managed securely, not committed)

## Planned Configuration Categories

### Application

- Application environment.
- Debug mode.
- Application secret.
- Backend base URL.
- Frontend base URL.

### Database

- PostgreSQL host.
- PostgreSQL port.
- Database name.
- Database username.
- Database password.
- Database connection pool settings.

### Redis

- Redis connection URL.
- Redis authentication where configured.
- Cache configuration.

### Authentication

- Session signing or encryption configuration.
- Cookie security settings.
- Session expiration.
- CSRF configuration.
- Token configuration for external API clients.

### Background Processing

- Celery broker URL.
- Celery result backend.
- Worker configuration.

### File Storage

- Storage provider.
- Private storage bucket.
- Storage credentials.
- Upload size limits.
- Allowed file types.

### Email and Notifications

- SMTP or notification provider.
- Sender address.
- Provider credentials.

### Observability

- Log level.
- Structured logging configuration.
- Error reporting configuration.
- Request correlation settings.

## Security Requirements

- Never commit `.env` files containing secrets.
- Maintain a sanitized `.env.example`.
- Use strong, unique production secrets.
- Do not reuse development credentials in production.
- Restrict access to production environment variables.
- Rotate compromised credentials immediately.
- Avoid logging passwords, tokens or sensitive personal information.

## Validation

The backend must validate required configuration during startup.

Missing or invalid critical configuration must prevent unsafe application startup.

## Backend Foundation Variables

| Variable | Purpose | Default or requirement |
|---|---|---|
| `APP_ENVIRONMENT` | `development`, `test`, `staging`, or `production` | `development` |
| `APP_NAME` | API application name | `OpenKundi API` |
| `APP_DEBUG` | Enables development debugging | `false` |
| `APP_SECRET` | Application secret | Required in production |
| `API_V1_PREFIX` | Versioned API prefix | `/api/v1` |
| `POSTGRES_DB` | PostgreSQL database name | Required |
| `POSTGRES_USER` | PostgreSQL username | Required |
| `POSTGRES_PASSWORD` | PostgreSQL password | Required |
| `POSTGRES_HOST` | PostgreSQL host | `127.0.0.1` |
| `POSTGRES_PORT` | PostgreSQL port | `5432` |
| `REDIS_PASSWORD` | Redis password | Required |
| `REDIS_HOST` | Redis host | `127.0.0.1` |
| `REDIS_PORT` | Redis port | `6380` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated allowed browser origins | `http://localhost:3000` |
| `TRUSTED_HOSTS` | Comma-separated permitted host names | `localhost,127.0.0.1,testserver` |
| `LOG_LEVEL` | Structured application log level | `INFO` |
| `SESSION_COOKIE_HTTPONLY` | Marks future session cookies HTTP-only | `true` |
| `SESSION_COOKIE_SECURE` | Requires secure future session cookies | Required as `true` in production |
| `SESSION_COOKIE_SAMESITE` | Future session cookie SameSite policy | `lax` |
| `CSRF_PROTECTION_READY` | Records that CSRF infrastructure is enabled for future cookie sessions | `true` |
| `SESSION_COOKIE_NAME` | Browser session cookie name | `openkundi_session` |
| `CSRF_COOKIE_NAME` | Double-submit CSRF cookie name | `openkundi_csrf` |
| `SESSION_IDLE_MINUTES` | Idle browser session lifetime | `30` |
| `SESSION_ABSOLUTE_HOURS` | Absolute browser session lifetime | `12` |
| `PASSWORD_MIN_LENGTH` | Minimum account password length | `12` |
| `PASSWORD_RECOVERY_MINUTES` | Password recovery token lifetime | `60` |
| `EXTERNAL_ACCESS_MINUTES` | External access-token lifetime | `15` |
| `EXTERNAL_REFRESH_DAYS` | External refresh-token lifetime | `30` |
| `AUTH_RATE_LIMIT` | Authentication attempts allowed in the rate window | `5` |
| `AUTH_RATE_WINDOW_SECONDS` | Authentication rate-window duration | `300` |
| `DEV_DASHBOARD_BOOTSTRAP_ENABLED` | Enables only the synthetic local developer account/workspace bootstrap | `false`; accepted only with `APP_ENVIRONMENT=development` |
| `DEV_DASHBOARD_BOOTSTRAP_PASSWORD` | Secret password for the synthetic developer fixture; never returned to the browser | Required when bootstrap is enabled; must meet `PASSWORD_MIN_LENGTH` |

## Frontend API Variable

| Variable | Purpose | Default or requirement |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | Browser-visible FastAPI API base URL, including `/api/v1` | `/api/v1` for same-origin proxy; use `http://127.0.0.1:8001/api/v1` for separate local servers |

This value is embedded into the frontend build and must not contain credentials or
other secrets. For local separate-server development, set it in
`frontend/.env.local`. Configure backend CORS for the frontend origin and keep
cookie credentials enabled; the session cookie is HTTP-only and state-changing
requests send the readable CSRF cookie in `X-CSRF-Token`.

`NEXT_PUBLIC_DEV_DASHBOARD_BOOTSTRAP_ENABLED` controls only whether the local
development login UI shows the synthetic fixture access button. Set it to `true`
in `frontend/.env.local` only when developing locally. It does not enable the
backend feature; the server-side `DEV_DASHBOARD_BOOTSTRAP_ENABLED` flag and
development environment validation remain authoritative.

When using `http://127.0.0.1:3000` for the frontend and the configured API at
`http://127.0.0.1:8001`, include that exact frontend origin in
`CORS_ALLOWED_ORIGINS` so browser cookies and CSRF requests remain usable.

## PostgreSQL and Migration Variables

The migration environment uses `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`.

Use an isolated PostgreSQL 18-compatible database for migration, RLS, and financial-trigger tests. SQLite does not verify the approved PostgreSQL constraints or policies.

Cookie lifetimes, password strength policy, refresh-token behavior, and authentication endpoints remain unresolved configuration decisions and must not be inferred from these readiness settings.

## Status

Backend variables above describe the current implementation; frontend configuration documents the API URL used by the current integration.