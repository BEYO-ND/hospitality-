"""Laundry schemas."""
import uuid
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
