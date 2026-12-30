
from pydantic import BaseModel, Field


class OrganizationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    country_code: str = Field(min_length=2, max_length=2, pattern=r"^[A-Z]{2}$")
    currency_code: str = Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    timezone: str = Field(min_length=1, max_length=100)


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    country_code: str | None = Field(default=None, min_length=2, max_length=2, pattern=r"^[A-Z]{2}$")
    currency_code: str | None = Field(default=None, min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    timezone: str | None = Field(default=None, min_length=1, max_length=100)


class MembershipUpdateRequest(BaseModel):
    status: str = Field(pattern=r"^(active|inactive|suspended|revoked)$")


class InvitationCreateRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
