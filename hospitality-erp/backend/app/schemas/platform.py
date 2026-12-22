"""Platform administration schemas."""
import uuid

from pydantic import EmailStr, Field

from app.schemas.base import ApiModel


class PlatformTenantCreate(ApiModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    region_code: str
    currency_code: str = Field(min_length=3, max_length=3)
    timezone: str = "UTC"


class PlatformTenantUpdate(ApiModel):
    name: str | None = None
    region_code: str | None = None
    timezone: str | None = None
    status: str | None = None
    # Optimistic lock: omit to keep last-write-wins behavior.
    version: int | None = Field(default=None, ge=1)


class PlatformAdminCreate(ApiModel):
    user_id: uuid.UUID


class PlatformAdminStatus(ApiModel):
    status: str
    version: int | None = Field(default=None, ge=1)


class PlatformTenantAdminCreate(ApiModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = None
    role_ids: list[uuid.UUID] = []
    department_id: uuid.UUID | None = None
    job_title: str | None = Field(default=None, max_length=120)


class PlatformPlanCreate(ApiModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    billing_interval: str = "monthly"


class PlatformModuleCreate(ApiModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    is_core: bool = False


class PlanModuleLink(ApiModel):
    module_id: uuid.UUID
    is_included: bool = True
