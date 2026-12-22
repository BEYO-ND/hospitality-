"""Procurement schemas."""
import uuid
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from app.schemas.base import ApiModel


class RequestLineCreate(ApiModel):
    description: str
    quantity: Decimal = Field(gt=0)
    estimated_unit_cost: Decimal = Field(ge=0)
    inventory_item_id: uuid.UUID | None = None
    uom_id: uuid.UUID | None = None
    tax_code_id: uuid.UUID | None = None


class RequestCreate(ApiModel):
    property_id: uuid.UUID
    department_id: uuid.UUID | None = None
    needed_by: date | None = None
    lines: list[RequestLineCreate] = Field(min_length=1)


class ApprovalDecision(ApiModel):
    decision: Literal["approved", "rejected"]


class OrderFromRequest(ApiModel):
    supplier_id: uuid.UUID
    legal_entity_id: uuid.UUID


class ReceiptLineCreate(ApiModel):
    purchase_order_line_id: uuid.UUID
    quantity: Decimal = Field(gt=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    location_id: uuid.UUID | None = None
    batch_id: uuid.UUID | None = None


class ReceiptCreate(ApiModel):
    warehouse_id: uuid.UUID
    receipt_number: str
    lines: list[ReceiptLineCreate] = Field(min_length=1)


class SupplierCreate(ApiModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=200)
    legal_name: str | None = None
    supplier_type: str = "goods"
    tax_id: str | None = None
    payment_term_days: int = Field(default=0, ge=0)
    address: dict | None = None


class SupplierContactCreate(ApiModel):
    contact_name: str = Field(min_length=1, max_length=160)
    role: str | None = None
    email: str | None = None
    phone: str | None = None
    is_primary: bool = False
