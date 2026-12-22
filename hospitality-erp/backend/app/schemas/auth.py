"""Authentication request and response schemas."""
import uuid

from pydantic import EmailStr, Field

from app.schemas.base import ApiModel


class LoginRequest(ApiModel):
    email: EmailStr
    password: str
    tenant_code: str


class RefreshRequest(ApiModel):
    refresh_token: str
    tenant_code: str


class LoginResponse(ApiModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    tenant_id: uuid.UUID
    membership_id: uuid.UUID


class ChangePasswordRequest(ApiModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class SwitchTenantRequest(ApiModel):
    tenant_id: uuid.UUID
