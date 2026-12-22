"""Inventory movement schemas."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class MovementCreate(ApiModel):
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


class StockCountCreate(ApiModel):
    property_id: uuid.UUID
    warehouse_id: uuid.UUID
    count_number: str
    counted_at: datetime


class CountLineCreate(ApiModel):
    item_id: uuid.UUID
    location_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None
    counted_quantity: Decimal = Field(ge=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)


class StockCountLines(ApiModel):
    lines: list[CountLineCreate] = Field(min_length=1)


class UomCreate(ApiModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=120)
    dimension: str = "quantity"


class ItemCreate(ApiModel):
    category_id: uuid.UUID
    base_uom_id: uuid.UUID
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=160)
    property_id: uuid.UUID | None = None
    is_batch_tracked: bool = False
    is_expiry_tracked: bool = False


class WarehouseCreate(ApiModel):
    property_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    warehouse_type: str = "main_store"


class LocationCreate(ApiModel):
    code: str = Field(min_length=1, max_length=40)
    name: str | None = None


class ReorderRuleCreate(ApiModel):
    item_id: uuid.UUID
    property_id: uuid.UUID | None = None
    warehouse_id: uuid.UUID | None = None
    reorder_level: Decimal = Field(ge=0)
    reorder_quantity: Decimal = Field(gt=0)


class BatchCreate(ApiModel):
    property_id: uuid.UUID
    item_id: uuid.UUID
    batch_number: str
    expiry_date: date | None = None
    supplier_id: uuid.UUID | None = None


class UomConversionCreate(ApiModel):
    from_uom_id: uuid.UUID
    to_uom_id: uuid.UUID
    factor: Decimal = Field(gt=0)
    effective_from: date
    effective_to: date | None = None
