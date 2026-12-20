"""Laundry schemas."""
import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class LaundryJobCreate(BaseModel):
    property_id: uuid.UUID
    service_mode: str = "internal"
    job_type: str = "wash"
    provider_id: uuid.UUID | None = None


class LaundryLineCreate(BaseModel):
    linen_type_id: uuid.UUID
    condition_code: str
    quantity: Decimal = Field(gt=0)
    linen_batch_id: uuid.UUID | None = None
    unit_cost: Decimal = Field(default=Decimal("0"), ge=0)


class LinenConditionChange(BaseModel):
    to_code: str
    quantity: Decimal = Field(gt=0)
    reason: str | None = None
    job_line_id: uuid.UUID | None = None


class ProviderPriceCreate(BaseModel):
    linen_type_id: uuid.UUID
    unit_price: Decimal = Field(ge=0)
    effective_from: date
    effective_to: date | None = None
