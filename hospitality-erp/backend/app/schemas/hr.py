"""HR leave and expense schemas."""
import uuid
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class LeaveDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    rejection_reason: str | None = None


class ExpenseReimburse(BaseModel):
    payment_id: uuid.UUID
    journal_entry_id: uuid.UUID


class LeaveTypeCreate(BaseModel):
    code: str
    name: str
    is_paid: bool = True
    requires_approval: bool = True
    accrual_rule: str = "none"
    default_entitlement_days: Decimal = Decimal("0")
    carry_over_allowed: bool = False


class ShiftCreate(BaseModel):
    property_id: uuid.UUID
    code: str
    name: str
    start_time: str
    end_time: str
    department_id: uuid.UUID | None = None
    break_minutes: int = 0
    grace_minutes: int = 0


class ClockIn(BaseModel):
    property_id: uuid.UUID
    employee_id: uuid.UUID
    shift_id: uuid.UUID | None = None
