# OpenKundi Organization and Tenant Access

**Status:** Organization registration, membership validation, workspace selection, and organization-scoped authorization are implemented.

## Organization registration

Only an authenticated active account may register an organization.

Registration is transactional:

1. Validate organization details.
2. Set the server actor context.
3. Insert the organization.
4. Set the organization tenant context.
5. Insert the active organization membership.
6. Create the approved system role templates and organization permission catalog.
7. Grant the Organization Administrator system role its active permissions.
8. Assign the role to the initial membership.
9. Create membership history and audit data.
10. Commit the transaction atomically.

Organization membership is distinct from the global user account. Registration does not grant platform-wide access.

Exact duplicate organization uniqueness is application-validated using organization name, country, and currency. Final organization uniqueness policy remains a product decision.

## Membership

Organization membership status must be `active` before organization access is granted.

Supported membership operations:

- Active membership listing by organization administrators.
- Pending invitation creation.
- Invitation acceptance by the matching account email.
- Invitation revocation.
- Membership status update.
- Membership removal/revoke.

Membership status updates may not be performed by the membership owner. Membership operations use the `memberships:read`, `memberships:invite`, and `memberships:update` permissions. Role administration is documented in [AUTHORIZATION.md](./AUTHORIZATION.md).

## Workspace selection

The authenticated account may list organizations with active memberships.

Workspace selection:

1. Resolves the authenticated account.
2. Sets transaction-scoped actor context.
3. Validates active membership for the requested organization.
4. Sets transaction-scoped organization RLS context.
5. Stores the active organization on the browser or external session.

An organization identifier from the client is never authorization evidence.

Switching organizations replaces the transaction organization context. Failed validation does not establish a tenant context.

## Tenant context

SQLAlchemy uses PostgreSQL `set_config(..., true)` to set transaction-local values:

- `app.current_actor_id`
- `app.current_organization_id`

The context is transaction-local and returns with the pooled connection after commit or rollback.

Organization membership RLS permits:

- Records in the current organization context.
- The authenticated user's own membership row for pre-authorization lookup.

The application dependency still performs server-side membership and status validation before setting organization context.

## RLS boundaries

RLS remains enabled for tenant-owned tables.

Migrations and privileged administrative operations must use restricted maintenance roles and must not use normal application RLS credentials as an unrestricted bypass.

Organization registration does not weaken RLS. It uses:

- Organization root inserts without organization_id.
- Actor context for membership lookup.
- Organization context for tenant row creation after organization insertion.

## Security limitations

This block does not implement:

- Governance leadership workflows.
- Cross-organization membership invitations beyond existing account email matching.
- Organization profile settings or branding operations.
- Final approval thresholds or finance workflows.

The Organization Administrator system role receives only the active permission catalog documented in [AUTHORIZATION.md](./AUTHORIZATION.md). Permissions for future business modules remain unresolved.
