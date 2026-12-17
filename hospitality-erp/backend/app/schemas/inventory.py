"""Inventory movement schemas."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class MovementCreate(BaseModel):
    property_id: uuid.UUID
    item_id: uuid.UUID
    warehouse_id: uuid.UUID
    uom_id: uuid.UUID
    movement_type: str
    quantity: Decimal = Field(gt=0)
    source_module: str
    idempotency_key: str
    unit_cost: Decimal | None = Field(default=None, ge=0)
    location_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None
    movement_date: date | None = None


class StockCountCreate(BaseModel):
    property_id: uuid.UUID
    warehouse_id: uuid.UUID
    count_number: str
    counted_at: datetime


class CountLineCreate(BaseModel):
    item_id: uuid.UUID
    location_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None
    counted_quantity: Decimal = Field(ge=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)


class StockCountLines(BaseModel):
    lines: list[CountLineCreate] = Field(min_length=1)
