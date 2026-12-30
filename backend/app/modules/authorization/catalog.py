from dataclasses import dataclass


@dataclass(frozen=True)
class PermissionDefinition:
    key: str
    name: str
    domain: str
    description: str


PERMISSION_CATALOG = (
    PermissionDefinition(
        key="memberships:read",
        name="Read organization memberships",
        domain="membership",
        description="View organization account membership records.",
    ),
    PermissionDefinition(
        key="memberships:invite",
        name="Manage membership invitations",
        domain="membership",
        description="Create and revoke organization membership invitations.",
    ),
    PermissionDefinition(
        key="memberships:update",
        name="Update organization memberships",
        domain="membership",
        description="Change or revoke organization account membership status.",
    ),
    PermissionDefinition(
        key="roles:read",
        name="Read roles and permissions",
        domain="role_administration",
        description="View organization roles, the permission catalog, and effective permissions.",
    ),
    PermissionDefinition(
        key="roles:update",
        name="Manage custom roles",
        domain="role_administration",
        description="Create or update custom roles and their permission grants.",
    ),
    PermissionDefinition(
        key="roles:assign",
        name="Assign organization roles",
        domain="role_administration",
        description="Assign or revoke organization roles and auditor access.",
    ),
    PermissionDefinition(
        key="audit:read",
        name="Read audit events",
        domain="audit",
        description="Read organization audit events only; this does not grant access to other organization data.",
    ),
)

PERMISSIONS_BY_KEY = {permission.key: permission for permission in PERMISSION_CATALOG}

SYSTEM_ROLE_TEMPLATES = (
    ("Organization Administrator", "Operational organization administration."),
    ("Project Coordinator", "Role template; grants no permissions by itself."),
    ("Finance Officer", "Role template; grants no permissions by itself."),
    ("General Staff or Volunteer", "Role template; grants no permissions by itself."),
)

ADMINISTRATOR_PERMISSION_KEYS = frozenset(
    permission.key for permission in PERMISSION_CATALOG
)
