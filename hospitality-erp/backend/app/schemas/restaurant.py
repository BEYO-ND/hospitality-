"""Restaurant order schemas."""
import uuid
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class OrderCreate(ApiModel):
    property_id: uuid.UUID
    outlet_id: uuid.UUID
    order_type: str = "dine_in"
    customer_type: str = "external_customer"
    guest_profile_id: uuid.UUID | None = None
    reservation_id: uuid.UUID | None = None
    folio_id: uuid.UUID | None = None


class OrderLineCreate(ApiModel):
    menu_item_id: uuid.UUID
    quantity: Decimal = Field(gt=0)
    idempotency_key: str
    description: str | None = None


class MenuItemCreate(ApiModel):
    property_id: uuid.UUID
    outlet_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    item_type: str = "food"
    description: str | None = None
    is_stock_tracked: bool = False
    inventory_item_id: uuid.UUID | None = None
    tax_code_id: uuid.UUID | None = None
    price: Decimal | None = Field(default=None, ge=0)


class PreparedUpdate(ApiModel):
    prepared_quantity: Decimal = Field(ge=0)


class DiscountCreate(ApiModel):
    code: str
    discount_type: str = "manual"
    amount: Decimal = Field(gt=0)
    order_line_id: uuid.UUID | None = None


class WasteCreate(ApiModel):
    inventory_item_id: uuid.UUID | None = None
    menu_item_id: uuid.UUID | None = None
    uom_id: uuid.UUID | None = None
    quantity: Decimal = Field(gt=0)
    cost_amount: Decimal = Field(ge=0)
    reason: str = "spoilage"
