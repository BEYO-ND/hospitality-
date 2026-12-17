"""Payroll schemas."""
import uuid
from datetime import date

from pydantic import BaseModel


class PayrollRunCreate(BaseModel):
    legal_entity_id: uuid.UUID
    accounting_book_id: uuid.UUID
    financial_period_id: uuid.UUID
    run_type: str = "regular"
    period_start: date
    period_end: date


class PayrollPost(BaseModel):
    journal_entry_id: uuid.UUID
