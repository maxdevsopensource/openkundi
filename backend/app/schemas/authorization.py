from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RoleCreateRequest(StrictRequest):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    permission_keys: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Role name must not be blank.")
        return normalized

    @field_validator("permission_keys")
    @classmethod
    def ensure_unique_permission_keys(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Permission keys must be unique.")
        return value


class RoleUpdateRequest(StrictRequest):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Role name must not be blank.")
        return normalized

    @model_validator(mode="after")
    def require_update_fields(self) -> "RoleUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one role field must be provided.")
        return self


class RolePermissionsRequest(StrictRequest):
    permission_keys: list[str] = Field(max_length=100)

    @field_validator("permission_keys")
    @classmethod
    def ensure_unique_permission_keys(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Permission keys must be unique.")
        return value


class MembershipRolesRequest(StrictRequest):
    role_ids: list[UUID] = Field(max_length=100)

    @field_validator("role_ids")
    @classmethod
    def ensure_unique_role_ids(cls, value: list[UUID]) -> list[UUID]:
        if len(set(value)) != len(value):
            raise ValueError("Role identifiers must be unique.")
        return value


class AuditorAssignmentCreateRequest(StrictRequest):
    user_id: UUID
    assignment_type: Literal["temporary", "permanent"]
    expires_at: datetime | None = None

    @model_validator(mode="after")
    def validate_expiry(self) -> "AuditorAssignmentCreateRequest":
        if self.assignment_type == "temporary" and self.expires_at is None:
            raise ValueError("Temporary auditor assignments require an expiry.")
        if self.expires_at is not None:
            if self.expires_at.tzinfo is None or self.expires_at.utcoffset() is None:
                raise ValueError("Auditor expiry must include a timezone.")
            if self.expires_at <= datetime.now(UTC):
                raise ValueError("Temporary auditor expiry must be in the future.")
        if self.assignment_type == "permanent" and self.expires_at is not None:
            raise ValueError("Permanent auditor assignments must not have an expiry.")
        return self
