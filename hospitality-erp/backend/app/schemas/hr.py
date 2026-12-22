"""HR leave and expense schemas."""
import uuid
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from app.schemas.base import ApiModel


class LeaveDecision(ApiModel):
    decision: Literal["approved", "rejected"]
    rejection_reason: str | None = None


class ExpenseReimburse(ApiModel):
    payment_id: uuid.UUID
    journal_entry_id: uuid.UUID


class LeaveTypeCreate(ApiModel):
    code: str
    name: str
    is_paid: bool = True
    requires_approval: bool = True
    accrual_rule: str = "none"
    default_entitlement_days: Decimal = Decimal("0")
    carry_over_allowed: bool = False


class ShiftCreate(ApiModel):
    property_id: uuid.UUID
    code: str
    name: str
    start_time: str
    end_time: str
    department_id: uuid.UUID | None = None
    break_minutes: int = 0
    grace_minutes: int = 0


class ClockIn(ApiModel):
    property_id: uuid.UUID
    employee_id: uuid.UUID
    shift_id: uuid.UUID | None = None


class PositionCreate(ApiModel):
    code: str
    name: str
    grade: str | None = None


class ContractCreate(ApiModel):
    contract_number: str
    contract_type: str = "full_time"
    start_date: date
    end_date: date | None = None
    position_id: uuid.UUID | None = None
    work_hours_per_week: Decimal | None = Field(default=None, ge=0)
    base_salary_amount: Decimal = Field(ge=0)
    pay_frequency: str = "monthly"
    status: str = "draft"


class PayrollComponentCreate(ApiModel):
    code: str
    name: str
    component_type: Literal["earning", "deduction", "employer"] = "earning"
    calculation_type: Literal["fixed", "hourly_rate", "percentage_of_base"] = "fixed"
    is_taxable: bool = True


class CompensationCreate(ApiModel):
    payroll_component_id: uuid.UUID
    effective_from: date
    effective_to: date | None = None
    amount: Decimal | None = Field(default=None, ge=0)
    percentage: Decimal | None = Field(default=None, ge=0)


class EmployeeCreate(ApiModel):
    employee_number: str
    first_name: str
    last_name: str
    hire_date: date
    display_name: str | None = None
    property_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    work_email: str | None = None
