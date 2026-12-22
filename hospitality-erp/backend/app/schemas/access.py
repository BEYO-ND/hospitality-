"""Access administration schemas."""
import uuid
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field

from app.schemas.base import ApiModel


class SettingValue(ApiModel):
    value: dict
    # Optimistic lock for updates; ignored when the setting is created.
    version: int | None = Field(default=None, ge=1)


class RoleCreate(ApiModel):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None


class MembershipRoleUpdate(ApiModel):
    role_ids: list[uuid.UUID]
    version: int | None = Field(default=None, ge=1)


class MembershipStatusUpdate(ApiModel):
    status: Literal["active", "suspended", "removed"]


class RolePermissionsUpdate(ApiModel):
    permission_ids: list[uuid.UUID]


class RoleUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    status: Literal["active", "inactive"] | None = None


class InvitationCreate(ApiModel):
    email: EmailStr
    initial_role_id: uuid.UUID | None = None


class UserCreate(ApiModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=120)
    role_ids: list[uuid.UUID] = []
    department_id: uuid.UUID | None = None
    job_title: str | None = Field(default=None, max_length=120)


class UserUpdate(ApiModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    department_id: uuid.UUID | None = None
    job_title: str | None = Field(default=None, max_length=120)


class PasswordReset(ApiModel):
    new_password: str = Field(min_length=8, max_length=128)


class InvitationCreated(ApiModel):
    invitation_id: uuid.UUID
    token: str
    expires_at: datetime


class AcceptInvitationRequest(ApiModel):
    token: str
    tenant_code: str
    email: EmailStr
    password: str


class AcceptInvitationResponse(ApiModel):
    tenant_id: uuid.UUID
    membership_id: uuid.UUID
    email: EmailStr
