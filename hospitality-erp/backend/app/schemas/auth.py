"""Authentication request and response schemas."""
import uuid

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    tenant_code: str


class RefreshRequest(BaseModel):
    refresh_token: str
    tenant_code: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    tenant_id: uuid.UUID
    membership_id: uuid.UUID
