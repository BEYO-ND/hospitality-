"""Access administration schemas."""
import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class SettingValue(BaseModel):
    value: dict


class RoleCreate(BaseModel):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None


class MembershipRoleUpdate(BaseModel):
    role_ids: list[uuid.UUID]


class InvitationCreate(BaseModel):
    email: EmailStr
    initial_role_id: uuid.UUID | None = None


class InvitationCreated(BaseModel):
    invitation_id: uuid.UUID
    token: str
    expires_at: datetime


class AcceptInvitationRequest(BaseModel):
    token: str
    tenant_code: str
    email: EmailStr
    password: str


class AcceptInvitationResponse(BaseModel):
    tenant_id: uuid.UUID
    membership_id: uuid.UUID
    email: EmailStr
