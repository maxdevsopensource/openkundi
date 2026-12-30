from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDMixin


class PlatformRole(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "platform_roles"
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("name", name="platform_roles_name_key"),)


class PlatformPermission(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "platform_permissions"
    key: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("key", name="platform_permissions_key_key"),)


class PlatformRolePermission(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "platform_role_permissions"
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("platform_roles.id", ondelete="CASCADE"), nullable=False)
    permission_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("platform_permissions.id", ondelete="CASCADE"), nullable=False)
    __table_args__ = (UniqueConstraint("role_id", "permission_id", name="platform_role_permissions_role_permission_key"),)


class PlatformAssignment(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "platform_assignments"
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("platform_roles.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    expires_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]


class OrganizationRole(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "organization_roles"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    role_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="custom",
        server_default="custom",
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="organization_roles_org_id_key"),
        UniqueConstraint("organization_id", "name", name="organization_roles_org_name_key"),
    )


class Permission(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "permissions"
    organization_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="permissions_org_id_key"),
        UniqueConstraint("organization_id", "key", name="permissions_org_key_key"),
        Index("ix_permissions_org_key", "organization_id", "key"),
    )


class OrganizationRolePermission(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "organization_role_permissions"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    permission_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="organization_role_permissions_org_id_key"),
        UniqueConstraint("organization_id", "role_id", "permission_id", name="organization_role_permissions_org_role_permission_key"),
        ForeignKeyConstraint(
            ["organization_id", "role_id"],
            ["organization_roles.organization_id", "organization_roles.id"],
            name="organization_role_permissions_org_role_fkey",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["organization_id", "permission_id"],
            ["permissions.organization_id", "permissions.id"],
            name="organization_role_permissions_org_permission_fkey",
            ondelete="RESTRICT",
        ),
    )


class OrganizationMembershipRole(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "organization_membership_roles"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    membership_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    revoked_at: Mapped[datetime | None]
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="organization_membership_roles_org_id_key"),
        UniqueConstraint("organization_id", "membership_id", "role_id", name="organization_membership_roles_org_membership_role_key"),
        ForeignKeyConstraint(
            ["organization_id", "membership_id"],
            ["organization_memberships.organization_id", "organization_memberships.id"],
            name="organization_membership_roles_org_membership_fkey",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["organization_id", "role_id"],
            ["organization_roles.organization_id", "organization_roles.id"],
            name="organization_membership_roles_org_role_fkey",
            ondelete="CASCADE",
        ),
    )


class RoleAssignmentHistory(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "role_assignment_history"
    organization_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    membership_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "membership_id"],
            ["organization_memberships.organization_id", "organization_memberships.id"],
            name="role_assignment_history_org_membership_fkey",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "role_id"],
            ["organization_roles.organization_id", "organization_roles.id"],
            name="role_assignment_history_org_role_fkey",
            ondelete="RESTRICT",
        ),
    )
