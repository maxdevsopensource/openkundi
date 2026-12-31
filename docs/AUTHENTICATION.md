# OpenKundi Authentication and Session Management

**Status:** Authentication foundation and pending-account registration UI are implemented. Email verification and policy acceptance remain backend blockers.

## Password security

- Password hashes use Argon2id through `argon2-cffi`.
- Plaintext passwords are never stored or logged.
- Password policy defaults to a minimum length of 12 characters.
- Composition rules such as mandatory symbol or mixed-case characters are not imposed.
- Password recovery and password change invalidate all existing sessions.
- Password hashes are rehashed when Argon2 parameters indicate an upgrade is needed.

The default may be changed through `PASSWORD_MIN_LENGTH`.

## Registration and account activation

`POST /api/v1/auth/register` creates an account with `status=pending_verification`, stores an Argon2id password hash, records an audit event, and does not create a browser session. Login accepts only active accounts, so registration alone cannot grant workspace access.

The registration endpoint does not currently issue, send, resend, or confirm email-verification tokens. Although verification endpoints appear in the API architecture contract, they are not implemented in the authentication router.

Policy consent is also not implemented. The registration schema accepts an optional `policy_acceptances` list of UUIDs, but the route does not resolve policy IDs, enforce required policies, or persist acceptance. There is no implemented API for resolving required policy versions or recording platform and organization-specific acceptance. The frontend therefore sends no acceptance claims and clearly reports that consent and verification remain incomplete.

Email-verification delivery and confirmation, account activation rules, published policy/version retrieval, organization-specific acceptance requirements, and immutable acceptance recording must be implemented before registered accounts can access workspaces or pilots rely on self-service onboarding.

## Local development dashboard fixture

The opt-in `POST /api/v1/auth/development/bootstrap` operation exists only for `APP_ENVIRONMENT=development` with `DEV_DASHBOARD_BOOTSTRAP_ENABLED=true` and a configured local-only fixture password. Startup rejects the flag in `test`, `staging`, and `production`; the route also requires a loopback client and an allowed browser origin.

It creates or reuses only the deterministic `SYNTH DEV Developer Fixture` account and `SYNTH DEV Local CBO Workspace`, using Argon2id for the configured fixture password and the normal browser session and CSRF-cookie flow. It creates no email-verification or policy-consent records. The synthetic account alone is marked active for local dashboard work; no other registration or login rule changes.

When the feature is disabled or the backend is outside development, login and existing sessions for this specific fixture are rejected. Disabling does not delete fixture data. Setup and disable instructions are in [INSTALLATION.md](../INSTALLATION.md).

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

## Account settings support

The dashboard account settings use `GET /api/v1/auth/session` for the signed-in account and current session expiry, `POST /api/v1/auth/password/change` for password changes, and `POST /api/v1/auth/sessions/revoke-all` for confirmed all-session revocation. These operations retain the normal HTTP-only session cookie and CSRF handling. The backend does not expose a device-by-device session list or individual session revocation.

Account name/email updates, profile-picture storage, personal notification preferences, language preferences, and accessibility preferences have no implemented account-settings API. The dashboard displays identity as read-only and identifies these capabilities as pending; it does not report unsaved changes as persisted. Theme choice is a browser-local preference, not an account record.

## Settings authorization boundaries

Organization settings read the active organization from the authenticated workspace and call organization-scoped routes. Membership, invitation, custom-role, and finance operations rely on their existing backend permission dependencies. No general organization-profile update, branding, notification preference, or governance configuration endpoint is implemented.

Platform role and permission tables are present in the data model, but no route currently evaluates platform-administrator assignments for application settings. System settings, feature availability, security policy, maintenance, and platform administration are therefore not exposed in the dashboard.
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
