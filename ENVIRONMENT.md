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

## Status

This is a configuration planning document. The exact variable names and defaults will be finalized during implementation.