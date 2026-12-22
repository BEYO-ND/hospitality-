"""Point of Sale request models."""
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import EmailStr, Field

from app.schemas.base import ApiModel


class PosSessionCreate(ApiModel):
    pairing_token: str = Field(min_length=1)
    email: EmailStr
    password: str = Field(min_length=1)


class TerminalCreate(ApiModel):
    property_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    outlet_id: uuid.UUID | None = None
    location_note: str | None = Field(default=None, max_length=160)
    device_key: str | None = Field(default=None, max_length=120)
    inventory_warehouse_id: uuid.UUID | None = None


class ShiftOpen(ApiModel):
    opening_float: Decimal = Field(default=Decimal("0"), ge=0)


class ShiftClose(ApiModel):
    counted_cash: Decimal = Field(ge=0)


class CashMovementCreate(ApiModel):
    movement_type: Literal["in", "out", "drop", "payout"]
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=1, max_length=255)


class SaleCreate(ApiModel):
    terminal_id: uuid.UUID
    shift_id: uuid.UUID
    property_id: uuid.UUID
    sale_type: str = Field(default="walk_in", max_length=30)
    guest_folio_id: uuid.UUID | None = None
    reservation_id: uuid.UUID | None = None
    tax_inclusive: bool = False


class SaleLineCreate(ApiModel):
    description: str = Field(min_length=1, max_length=255)
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)
    idempotency_key: str = Field(min_length=1, max_length=120)
    menu_item_id: uuid.UUID | None = None
    inventory_item_id: uuid.UUID | None = None
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0)


class DiscountApply(ApiModel):
    discount_amount: Decimal = Field(ge=0)


class AdjustmentsApply(ApiModel):
    tip_amount: Decimal | None = Field(default=None, ge=0)
    service_charge_amount: Decimal | None = Field(default=None, ge=0)
    tip_distribution: Literal["pooled", "individual"] | None = None
    service_charge_distribution: Literal["house", "staff"] | None = None


class PaymentCreate(ApiModel):
    method: str = Field(pattern="^(cash|card|room_charge|wallet|other)$")
    amount: Decimal = Field(gt=0)
    idempotency_key: str = Field(min_length=1, max_length=120)
    reference: str | None = Field(default=None, max_length=120)
    paid_at: datetime | None = None


class VoidRequest(ApiModel):
    reason: str | None = Field(default=None, max_length=500)


class RefundLineCreate(ApiModel):
    sale_line_id: uuid.UUID
    quantity: Decimal = Field(gt=0)


class RefundCreate(ApiModel):
    amount: Decimal | None = Field(default=None, gt=0)
    reason: str = Field(min_length=1, max_length=2000)
    payment_id: uuid.UUID | None = None
    receipt_id: uuid.UUID | None = None
    lines: list[RefundLineCreate] = []


class RefundDecision(ApiModel):
    approve: bool


class HoldSaleCreate(ApiModel):
    label: str = Field(min_length=1, max_length=80)
    note: str | None = Field(default=None, max_length=500)


class ResumeSale(ApiModel):
    terminal_id: uuid.UUID
    shift_id: uuid.UUID
