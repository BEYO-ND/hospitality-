"""Payroll schemas."""
import uuid
from datetime import date

from app.schemas.base import ApiModel


class PayrollRunCreate(ApiModel):
    legal_entity_id: uuid.UUID
    accounting_book_id: uuid.UUID
    financial_period_id: uuid.UUID
    run_type: str = "regular"
    period_start: date
    period_end: date


class PayrollPost(ApiModel):
    journal_entry_id: uuid.UUID
