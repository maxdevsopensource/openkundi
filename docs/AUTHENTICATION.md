# OpenKundi Authentication and Session Management

**Status:** Authentication foundation implemented; organization membership and frontend integration remain separate blocks.

## Password security

- Password hashes use Argon2id through `argon2-cffi`.
- Plaintext passwords are never stored or logged.
- Password policy defaults to a minimum length of 12 characters.
- Composition rules such as mandatory symbol or mixed-case characters are not imposed.
- Password recovery and password change invalidate all existing sessions.
- Password hashes are rehashed when Argon2 parameters indicate an upgrade is needed.

The default may be changed through `PASSWORD_MIN_LENGTH`.

## Browser sessions

Browser authentication uses HTTP-only, secure-in-production cookies.

- Session cookie: `openkundi_session`
- CSRF cookie: `openkundi_csrf`
- CSRF header: `X-CSRF-Token`
- Idle lifetime default: 30 minutes
- Absolute lifetime default: 12 hours
- Session identifiers are random secrets stored only as SHA-256 hashes
- Session values are never stored in localStorage

Cookie names and lifetimes are configurable through environment variables. Browser sessions use:

- `SESSION_COOKIE_HTTPONLY=true`
- `SESSION_COOKIE_SECURE=true` in production
- `SESSION_COOKIE_SAMESITE=lax` by default
- `SESSION_COOKIE_NAME=openkundi_session`
- `CSRF_COOKIE_NAME=openkundi_csrf`

## CSRF frontend integration

The login response sets a readable CSRF cookie and an HTTP-only session cookie.

For every state-changing browser request:

1. Read `openkundi_csrf`.
2. Submit it as `X-CSRF-Token`.
3. Submit the browser cookies automatically using the frontend HTTP client.

CSRF validation is not required for login or external bearer-token requests. It is required for cookie-authenticated logout, password change, and session revocation.

The frontend must never store the session credential or a password in localStorage.

## External API clients

External clients use:

- `POST /api/v1/auth/token`
- `POST /api/v1/auth/refresh`

The token endpoint returns a short-lived bearer access token and refresh credential.

Defaults:

- Access credential lifetime: 15 minutes
- Refresh credential lifetime: 30 days

Refresh credentials rotate on use. A refresh token stored in `user_sessions.refresh_token_hash` is hashed, never persisted in plaintext.

Refresh reuse revokes the session and creates an audit event. Browser cookies are not used by external clients.

## Session revocation

- `POST /api/v1/auth/logout` revokes the current browser or bearer session.
- `POST /api/v1/auth/sessions/revoke-all` revokes all sessions for the account.
- Password change and password reset revoke all sessions.
- Token and password-reset reuse are rejected.

## Authentication dependencies

FastAPI dependencies provide:

- `get_optional_account`
- `get_current_account`
- `get_current_session`
- `require_permission` for server-side organization permission checks

Organization RBAC and the active permission catalog are documented in [AUTHORIZATION.md](./AUTHORIZATION.md).

## Audit events

Authentication operations record audit events for:

- Account registration
- Login success and failure
- External login
- Logout
- Password change
- Password recovery
- Password reset
- Session revocation
- Refresh-token reuse

Audit metadata does not contain passwords, password hashes, session secrets, CSRF tokens, or refresh tokens.

## Rate limiting

Redis-backed counters protect registration, login, external login, and password recovery. The development fallback uses process-local memory when Redis is unavailable.

Defaults:

- Maximum 5 attempts
- 300-second window

Rate limits are configurable through `AUTH_RATE_LIMIT` and `AUTH_RATE_WINDOW_SECONDS`.
