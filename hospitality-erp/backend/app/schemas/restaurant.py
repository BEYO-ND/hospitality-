"""Restaurant order schemas."""
import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    property_id: uuid.UUID
    outlet_id: uuid.UUID
    order_type: str = "dine_in"
    customer_type: str = "external_customer"
    guest_profile_id: uuid.UUID | None = None
    reservation_id: uuid.UUID | None = None
    folio_id: uuid.UUID | None = None


class OrderLineCreate(BaseModel):
    menu_item_id: uuid.UUID
    quantity: Decimal = Field(gt=0)
    idempotency_key: str
    description: str | None = None


class PreparedUpdate(BaseModel):
    prepared_quantity: Decimal = Field(ge=0)
