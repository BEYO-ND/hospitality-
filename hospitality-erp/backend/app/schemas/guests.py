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
