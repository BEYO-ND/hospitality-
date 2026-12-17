"""Platform administration schemas."""
import uuid

from pydantic import BaseModel, Field


class PlatformTenantCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    region_code: str
    currency_code: str = Field(min_length=3, max_length=3)
    timezone: str = "UTC"


class PlatformTenantUpdate(BaseModel):
    name: str | None = None
    region_code: str | None = None
    timezone: str | None = None
    status: str | None = None


class PlatformAdminCreate(BaseModel):
    user_id: uuid.UUID


class PlatformAdminStatus(BaseModel):
    status: str
