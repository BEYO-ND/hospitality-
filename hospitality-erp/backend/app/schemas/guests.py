"""Folio and payment schemas."""
import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class AllocationCreate(BaseModel):
    folio_line_id: uuid.UUID
    amount: Decimal = Field(gt=0)


class FolioPaymentCreate(BaseModel):
    method: str
    amount: Decimal = Field(gt=0)
    idempotency_key: str
    reference: str | None = None
    allocations: list[AllocationCreate] | None = None


class GuestProfileCreate(BaseModel):
    guest_type: str = "individual"
    first_name: str | None = None
    last_name: str | None = None
    company_name: str | None = None
    email: str | None = None
    phone: str | None = None
    id_type: str | None = None
    id_number: str | None = None
    user_id: uuid.UUID | None = None


class RefundCreate(BaseModel):
    payment_id: uuid.UUID | None = None
    deposit_id: uuid.UUID | None = None
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=1, max_length=160)


class RefundDecision(BaseModel):
    approve: bool


class RefundProcess(BaseModel):
    finance_reference: str

