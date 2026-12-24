"""Folio and payment schemas."""
import uuid
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class AllocationCreate(ApiModel):
    folio_line_id: uuid.UUID
    amount: Decimal = Field(gt=0)


class FolioPaymentCreate(ApiModel):
    method: str
    amount: Decimal = Field(gt=0)
    idempotency_key: str
    reference: str | None = None
    allocations: list[AllocationCreate] | None = None


class DepositCreate(ApiModel):
    amount: Decimal = Field(gt=0)
    method: str = Field(min_length=1, max_length=30)
    reference: str | None = Field(default=None, max_length=120)


class GuestProfileCreate(ApiModel):
    guest_type: str = "individual"
    first_name: str | None = None
    last_name: str | None = None
    company_name: str | None = None
    email: str | None = None
    phone: str | None = None
    id_type: str | None = None
    id_number: str | None = None
    user_id: uuid.UUID | None = None


class RefundCreate(ApiModel):
    payment_id: uuid.UUID | None = None
    deposit_id: uuid.UUID | None = None
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=1, max_length=160)


class RefundDecision(ApiModel):
    approve: bool


class RefundProcess(ApiModel):
    finance_reference: str

