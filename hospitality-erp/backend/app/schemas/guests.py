"""Folio and payment schemas."""
import uuid
from datetime import date
from decimal import Decimal
from typing import Literal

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
    guest_type: Literal["individual", "company"] = "individual"
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)
    company_name: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=40)
    id_type: str | None = Field(default=None, max_length=40)
    id_number: str | None = Field(default=None, max_length=80)
    date_of_birth: date | None = None
    address: dict | None = None
    preferences: dict | None = None
    user_id: uuid.UUID | None = None


class GuestProfileUpdate(ApiModel):
    guest_type: Literal["individual", "company"] | None = None
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)
    company_name: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=40)
    id_type: str | None = Field(default=None, max_length=40)
    id_number: str | None = Field(default=None, max_length=80)
    date_of_birth: date | None = None
    address: dict | None = None
    preferences: dict | None = None
    status: Literal["active", "inactive"] | None = None


class RefundCreate(ApiModel):
    payment_id: uuid.UUID | None = None
    deposit_id: uuid.UUID | None = None
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=1, max_length=160)


class RefundDecision(ApiModel):
    approve: bool


class RefundProcess(ApiModel):
    finance_reference: str

