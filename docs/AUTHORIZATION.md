# OpenKundi Roles and Authorization

**Status:** Organization RBAC, permission evaluation, role administration, auditor assignment, and the audit-event read endpoint are implemented for the active permission subset.

## Permission identifiers and scope

Permission identifiers use `domain:action`. The organization-scoped catalog is stored in `permissions`; platform permissions remain separate in `platform_permissions`. No permission is inferred from a role title, governance position, client payload, or organization identifier.

| Identifier | Name | Domain | Authorized action | Scope and restrictions |
|---|---|---|---|---|
| `memberships:read` | Read organization memberships | Membership | List account memberships in the active organization | Requires active membership; exposes no other organization's members |
| `memberships:invite` | Manage membership invitations | Membership | Create and revoke invitations | Requires active membership and this permission |
| `memberships:update` | Update organization memberships | Membership | Change or revoke account membership status | A member cannot change their own membership through the membership routes |
| `roles:read` | Read roles and permissions | Role administration | List roles, permission catalog, and another active membership's effective permissions | Requires active membership; only organization-scoped records are returned |
| `roles:update` | Manage custom roles | Role administration | Create/update custom roles and replace their grants | Custom grants must be a subset of the actor's current effective permissions; system roles cannot be changed |
| `roles:assign` | Assign organization roles | Role administration | Replace role assignments for another active membership; manage auditor assignments | Self-assignment is rejected; every role and membership is scoped to the path organization |
| `audit:read` | Read audit events | Audit | Read the organization's paginated audit event list | Auditor access is limited to this endpoint and its organization; event metadata and secrets are omitted |

The active catalog deliberately does not define finance, governance-workflow, member-record, project, meeting, document, report/export, notification, or settings permissions. Those modules do not have implemented operations in this block. Future identifiers require an approved contract and implementation.

Platform role, permission, and assignment tables exist separately from organization RBAC, but no current route resolves platform-admin assignments or authorizes system-settings operations. Application settings remain unavailable until a platform authorization dependency and settings API are implemented.

The Block 21 finance backend uses proposed finance, contribution, income, expense, payment, approval, reversal and reconciliation identifiers. These keys are intentionally absent from `PERMISSIONS_BY_KEY`, so finance routes deny access until owner-approved identifiers are activated in the active catalog.

Block 18 governance backend routes are implemented only against this active catalogue. Governance mutations conservatively use existing organization role-administration or membership permissions until dedicated governance identifiers are approved. Governance office holders do not receive these permissions by title.

## Role architecture

Administrative roles grant operational permissions. The database distinguishes seeded system templates (`role_type=system`) from organization-created custom roles (`role_type=custom`).

Current system templates:

- **Organization Administrator** — receives the active catalog required for membership, role administration, and audit-read operations at organization creation or migration.
- **Project Coordinator**, **Finance Officer**, and **General Staff or Volunteer** — available as empty templates; none receives permissions by title.

System role templates are immutable through the role API. Custom roles are organization-scoped, can hold multiple active permission grants, and can be assigned to multiple memberships. Role deletion is not exposed; assignments are revoked and retained for history.

Only the initial Organization Administrator role is granted active permissions by default. An administrator may assign a custom role only with permissions they currently hold. This prevents a custom role from exceeding the authority of its assigning administrator. Permission evaluation reads current database assignments for each request; it does not use a stale application cache.

Role assignment replacement validates that:

1. The target membership is active and belongs to the selected organization.
2. Every role is active and belongs to that same organization.
3. Each assigned role's effective permissions are a subset of the actor's effective permissions.
4. The actor is not assigning roles to their own membership.

Assignments and revocations append `role_assignment_history` records and create audit events. Removing a permission grant deletes only the current grant; the audit event records the resulting permission set.

## Administrative roles and governance positions

Governance offices are not administrative roles. `governance_positions` and `governance_assignments` remain separate from `organization_roles` and `organization_membership_roles`. A position such as Chairperson, Secretary, or Treasurer does not grant application permissions. A person may hold an administrative role and a governance position independently.

This block does not implement governance-structure or appointment workflows. The existing governance tables remain unused by RBAC.

## Permission evaluation and FastAPI dependencies

`require_permission()` is the reusable route dependency. It:

1. Resolves the authenticated active account.
2. Validates active membership in the organization and sets transaction-scoped actor and organization RLS context.
3. Loads current grants through active membership-role, active organization-role, active role-permission, and active permission rows.
4. Evaluates all requested permissions by default; callers can explicitly request any-of behavior.
5. Returns a consistent `403` for an authenticated member missing the required permission.

Missing or inactive membership is rejected before permission evaluation. Auditor-enabled use is explicitly limited to `audit:read`; it cannot be enabled for broader organization routes.

The organization permission list shows the caller's effective permissions. The membership permission endpoint requires `roles:read` and only exposes the effective permissions of an active membership in the current tenant.

## Custom-role and membership operations

The implemented API includes:

- List roles and the active permission catalog.
- Create and update custom roles.
- Replace permissions on custom roles.
- Replace a membership's active role assignments.
- View effective permissions for an active membership or the caller.

Payloads reject unrecognized fields, including client-supplied permission lists on operations that do not accept them. Unknown permission keys and roles outside the current organization are not accepted.

## Auditor access

Auditor access uses the existing `auditor_assignments` and `auditor_access_history` tables rather than a governance position or a general-purpose role.

- Temporary assignments require a timezone-aware future expiry.
- Permanent assignments have no expiry and remain active until revoked.
- An assignment is organization-scoped and may belong to a user who is not an organization member.
- Active assignments grant only `audit:read`.
- Creating or revoking an auditor assignment requires both `roles:assign` and `audit:read`.
- Expiration and revocation are checked on every authorized request.
- The audit-event endpoint returns paginated event identifiers, actor, action, resource type/identifier, outcome, and timestamp. It omits arbitrary metadata.
- Auditor assignments do not permit organization profile, membership, role, finance, or other module access.

No maximum temporary-assignment duration is imposed yet. Wider auditor data access, audit retention, and platform-auditor interactions remain unapproved.

## Tenant isolation and database integrity

Authorization queries always include the current `organization_id` and run after membership validation and transaction-scoped RLS context establishment. Composite foreign keys now enforce same-organization references between:

- Membership-role assignments and their membership/role.
- Role-permission grants and their role/permission.
- Role-assignment history and its membership/role.
- Auditor-access history and its assignment.

The organization permission catalog has a per-organization unique key. Its permission grants reference organization-owned catalog rows; platform permissions are not implicitly available to organization roles. Revocations take effect on the next request because effective permissions are queried from PostgreSQL each time.

The authorization migration also makes invitation and auditor expiry timestamps timezone-aware, interpreting existing naive values as UTC, consistent with the existing application writes.

## Audit events

Role creation/update, permission replacement, membership-role replacement, and auditor assignment/revocation create organization-scoped audit events. Events record the actor, organization, action, affected resource, outcome, and safe identifiers/permission keys. Credential and session secrets are never included. Audit-event reads are tenant-scoped and return no free-form event metadata.

## Outstanding decisions

- Permission identifiers and exact policy boundaries for unimplemented product domains.
- Whether/when finance-role exclusivity should be enforced; no financial role policy is activated in this block.
- A maximum duration for temporary auditor assignments and broader auditor access boundaries.
- Platform auditor interactions with organization-level auditor assignments.
- Whether custom roles need archive/history APIs or additional organizational governance controls.
- Last-administrator protection and other organization-specific delegation rules.

