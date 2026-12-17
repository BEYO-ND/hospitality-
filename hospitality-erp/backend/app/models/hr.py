"""HR models - foundation (DB-12, part 1). No employee-to-user link (R-10)."""
import uuid
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Employee(Base):
    __tablename__ = "employee"
    __table_args__ = (
        UniqueConstraint("tenant_id", "employee_number", name="uq_employee_number"),
        UniqueConstraint("tenant_id", "id", name="uq_employee_tenant_id"),
        CheckConstraint("termination_date IS NULL OR termination_date >= hire_date", name="ck_employee_dates"),
        CheckConstraint("status = 'terminated' OR termination_date IS NULL", name="ck_employee_termination"),
        CheckConstraint("status IN ('active','on_leave','suspended','terminated')", name="ck_employee_status"),
        Index("ix_employee_property", "tenant_id", "property_id"),
        Index("ix_employee_number", "tenant_id", "employee_number"),
        Index("ix_employee_status", "tenant_id", "status"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    employee_number: Mapped[str] = mapped_column(String(60))
    first_name: Mapped[str] = mapped_column(String(120))
    last_name: Mapped[str] = mapped_column(String(120))
    display_name: Mapped[str] = mapped_column(String(200))
    work_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hire_date: Mapped[date] = mapped_column(Date)
    termination_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Position(Base):
    __tablename__ = "position"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_position_code"),
        UniqueConstraint("tenant_id", "id", name="uq_position_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_position_status"),
        Index("ix_position_code", "tenant_id", "code"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    grade: Mapped[str | None] = mapped_column(String(60), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmploymentContract(Base):
    __tablename__ = "employment_contract"
    __table_args__ = (
        UniqueConstraint("tenant_id", "employee_id", "contract_number", name="uq_employment_contract_number"),
        UniqueConstraint("tenant_id", "id", name="uq_employment_contract_tenant_id"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_contract_dates"),
        CheckConstraint("base_salary_amount >= 0 AND (work_hours_per_week IS NULL OR work_hours_per_week >= 0)", name="ck_contract_amounts"),
        CheckConstraint("status IN ('draft','active','expired','terminated')", name="ck_contract_status"),
        Index("ix_contract_employee", "tenant_id", "employee_id", "start_date"),
        Index("ix_contract_position", "tenant_id", "position_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    contract_number: Mapped[str] = mapped_column(String(60))
    position_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    contract_type: Mapped[str] = mapped_column(String(30))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    work_hours_per_week: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    base_salary_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    pay_frequency: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmployeeAssignment(Base):
    __tablename__ = "employee_assignment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_employee_assignment_tenant_id"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_assignment_dates"),
        CheckConstraint("status IN ('active','inactive')", name="ck_assignment_status"),
        Index("ix_assignment_employee", "tenant_id", "employee_id", "effective_from"),
        Index("ix_assignment_property", "tenant_id", "property_id", "effective_from"),
        Index("ix_assignment_cost_center", "tenant_id", "cost_center_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    position_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    cost_center_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    assignment_type: Mapped[str] = mapped_column(String(20))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Shift(Base):
    __tablename__ = "shift"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_shift_code"),
        UniqueConstraint("tenant_id", "id", name="uq_shift_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_shift_scope_id"),
        CheckConstraint("start_time <> end_time", name="ck_shift_time"),
        CheckConstraint("break_minutes >= 0 AND grace_minutes >= 0", name="ck_shift_minutes"),
        CheckConstraint("status IN ('active','inactive')", name="ck_shift_status"),
        Index("ix_shift_property", "tenant_id", "property_id"),
        Index("ix_shift_code", "tenant_id", "property_id", "code"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    break_minutes: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    grace_minutes: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ShiftAssignment(Base):
    __tablename__ = "shift_assignment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "employee_id", "shift_id", "effective_from", name="uq_shift_assignment"),
        UniqueConstraint("tenant_id", "id", name="uq_shift_assignment_tenant_id"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_shift_assignment_dates"),
        CheckConstraint("recurrence_rule IN ('none','daily','weekly','specific_dates')", name="ck_recurrence_rule"),
        CheckConstraint("status IN ('active','inactive')", name="ck_shift_assignment_status"),
        Index("ix_shift_assignment_employee", "tenant_id", "employee_id", "effective_from"),
        Index("ix_shift_assignment_shift", "tenant_id", "property_id", "shift_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    shift_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    recurrence_rule: Mapped[str] = mapped_column(String(80), server_default=text("'none'"))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AttendanceRecord(Base):
    __tablename__ = "attendance_record"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_attendance_tenant_id"),
        CheckConstraint("clock_out_at IS NULL OR clock_in_at IS NULL OR clock_out_at >= clock_in_at", name="ck_attendance_times"),
        CheckConstraint("hours_worked >= 0 AND overtime_hours >= 0 AND break_minutes >= 0", name="ck_attendance_hours"),
        CheckConstraint("replaced_by_id <> id", name="ck_attendance_no_self_replace"),
        CheckConstraint("status IN ('open','completed','corrected','replaced')", name="ck_attendance_status"),
        Index("ix_attendance_employee", "tenant_id", "employee_id", "work_date"),
        Index("ix_attendance_property", "tenant_id", "property_id", "work_date"),
        Index("ix_attendance_shift", "tenant_id", "shift_id", "work_date"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    shift_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    work_date: Mapped[date] = mapped_column(Date)
    clock_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    clock_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    break_minutes: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    hours_worked: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    overtime_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    source: Mapped[str] = mapped_column(String(20), server_default=text("'manual'"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    replaced_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LeaveType(Base):
    __tablename__ = "leave_type"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_leave_type_code"),
        UniqueConstraint("tenant_id", "id", name="uq_leave_type_tenant_id"),
        CheckConstraint("default_entitlement_days >= 0", name="ck_leave_entitlement"),
        CheckConstraint("accrual_rule IN ('none','monthly','annual','manual')", name="ck_leave_accrual_rule"),
        CheckConstraint("status IN ('active','inactive')", name="ck_leave_type_status"),
        Index("ix_leave_type_code", "tenant_id", "code"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    is_paid: Mapped[bool] = mapped_column(server_default=text("true"))
    requires_approval: Mapped[bool] = mapped_column(server_default=text("true"))
    accrual_rule: Mapped[str] = mapped_column(String(30), server_default=text("'none'"))
    default_entitlement_days: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    carry_over_allowed: Mapped[bool] = mapped_column(server_default=text("false"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LeaveBalance(Base):
    __tablename__ = "leave_balance"
    __table_args__ = (
        UniqueConstraint("tenant_id", "employee_id", "leave_type_id", "year", name="uq_leave_balance"),
        UniqueConstraint("tenant_id", "id", name="uq_leave_balance_tenant_id"),
        CheckConstraint(
            "opening_days >= 0 AND accrued_days >= 0 AND used_days >= 0 AND closing_days >= 0 "
            "AND closing_days = opening_days + accrued_days - used_days",
            name="ck_leave_balance_days",
        ),
        Index("ix_leave_balance_employee", "tenant_id", "employee_id", "year"),
        Index("ix_leave_balance_type", "tenant_id", "leave_type_id", "year"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    leave_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    year: Mapped[int] = mapped_column(Integer)
    opening_days: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    accrued_days: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    used_days: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    closing_days: Mapped[Decimal] = mapped_column(Numeric(8, 2), server_default=text("0"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LeaveRequest(Base):
    __tablename__ = "leave_request"
    __table_args__ = (
        UniqueConstraint("tenant_id", "request_number", name="uq_leave_request_number"),
        UniqueConstraint("tenant_id", "id", name="uq_leave_request_tenant_id"),
        CheckConstraint("end_date >= start_date AND days_requested > 0", name="ck_leave_request_dates"),
        CheckConstraint(
            "status IN ('approved','rejected','taken') OR (approved_by IS NULL AND approved_at IS NULL)",
            name="ck_leave_request_approval",
        ),
        CheckConstraint("status <> 'rejected' OR rejection_reason IS NOT NULL", name="ck_leave_request_reject"),
        CheckConstraint(
            "status IN ('draft','submitted','approved','rejected','taken','cancelled')", name="ck_leave_request_status"
        ),
        Index("ix_leave_request_employee", "tenant_id", "employee_id", "start_date"),
        Index("ix_leave_request_type", "tenant_id", "leave_type_id", "status"),
        Index("ix_leave_request_approval", "tenant_id", "approval_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    leave_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    request_number: Mapped[str] = mapped_column(String(60))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    days_requested: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    approval_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LeaveTransaction(Base):
    __tablename__ = "leave_transaction"
    __table_args__ = (
        CheckConstraint("days <> 0", name="ck_leave_transaction_days"),
        CheckConstraint(
            "transaction_type IN ('accrual','usage','adjustment','carry_over','reversal')", name="ck_leave_transaction_type"
        ),
        Index("ix_leave_transaction_balance", "tenant_id", "leave_balance_id", "transaction_date"),
        Index("ix_leave_transaction_employee", "tenant_id", "employee_id", "year"),
        Index("ix_leave_transaction_request", "tenant_id", "leave_request_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    leave_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    leave_request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    leave_balance_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    transaction_type: Mapped[str] = mapped_column(String(30))
    days: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    transaction_date: Mapped[date] = mapped_column(Date)
    year: Mapped[int] = mapped_column(Integer)
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PayrollComponent(Base):
    __tablename__ = "payroll_component"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_payroll_component_code"),
        UniqueConstraint("tenant_id", "id", name="uq_payroll_component_tenant_id"),
        CheckConstraint("component_type IN ('earning','deduction','employer')", name="ck_payroll_component_type"),
        CheckConstraint("calculation_type IN ('fixed','hourly_rate','percentage_of_base')", name="ck_payroll_calculation_type"),
        CheckConstraint("status IN ('active','inactive')", name="ck_payroll_component_status"),
        Index("ix_payroll_component_code", "tenant_id", "code"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    component_type: Mapped[str] = mapped_column(String(20))
    calculation_type: Mapped[str] = mapped_column(String(30))
    is_taxable: Mapped[bool] = mapped_column(server_default=text("true"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmployeeCompensation(Base):
    __tablename__ = "employee_compensation"
    __table_args__ = (
        UniqueConstraint("tenant_id", "employee_id", "payroll_component_id", "effective_from", name="uq_employee_compensation"),
        UniqueConstraint("tenant_id", "id", name="uq_employee_compensation_tenant_id"),
        CheckConstraint(
            "(amount IS NOT NULL AND percentage IS NULL) OR (amount IS NULL AND percentage IS NOT NULL)",
            name="ck_compensation_value",
        ),
        CheckConstraint("amount IS NULL OR amount >= 0", name="ck_compensation_amount"),
        CheckConstraint("percentage IS NULL OR percentage >= 0", name="ck_compensation_percentage"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_compensation_dates"),
        Index("ix_employee_compensation_employee", "tenant_id", "employee_id", "effective_from"),
        Index("ix_employee_compensation_component", "tenant_id", "payroll_component_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    payroll_component_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    percentage: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PayrollRun(Base):
    __tablename__ = "payroll_run"
    __table_args__ = (
        UniqueConstraint("tenant_id", "legal_entity_id", "run_number", name="uq_payroll_run_number"),
        UniqueConstraint("tenant_id", "id", name="uq_payroll_run_tenant_id"),
        UniqueConstraint("tenant_id", "accounting_book_id", "id", name="uq_payroll_run_scope_id"),
        CheckConstraint("period_start <= period_end", name="ck_payroll_run_dates"),
        CheckConstraint(
            "total_gross >= 0 AND total_deductions >= 0 AND total_net >= 0 AND total_net = total_gross - total_deductions",
            name="ck_payroll_run_amounts",
        ),
        CheckConstraint(
            "status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_by IS NOT NULL AND posted_at IS NOT NULL)",
            name="ck_payroll_run_post",
        ),
        CheckConstraint("status IN ('draft','calculated','approved','posted','cancelled')", name="ck_payroll_run_status"),
        Index("ix_payroll_run_entity", "tenant_id", "legal_entity_id", "period_start"),
        Index("ix_payroll_run_period", "tenant_id", "financial_period_id"),
        Index("ix_payroll_run_status", "tenant_id", "status", "period_start"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    financial_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    run_number: Mapped[str] = mapped_column(String(60))
    run_type: Mapped[str] = mapped_column(String(20))
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    total_gross: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_deductions: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_net: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    calculated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approval_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    posted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PayrollRunLine(Base):
    __tablename__ = "payroll_run_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "payroll_run_id", "employee_id", name="uq_payroll_run_line"),
        UniqueConstraint("tenant_id", "id", name="uq_payroll_run_line_tenant_id"),
        CheckConstraint(
            "gross_amount >= 0 AND deductions_amount >= 0 AND net_amount >= 0 AND net_amount = gross_amount - deductions_amount",
            name="ck_payroll_line_amounts",
        ),
        CheckConstraint("status <> 'posted' OR journal_line_id IS NOT NULL", name="ck_payroll_line_post"),
        CheckConstraint("status IN ('calculated','approved','posted')", name="ck_payroll_line_status"),
        Index("ix_payroll_line_run", "tenant_id", "payroll_run_id"),
        Index("ix_payroll_line_employee", "tenant_id", "employee_id", "created_at"),
        Index("ix_payroll_line_cost_center", "tenant_id", "cost_center_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    payroll_run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    cost_center_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    deductions_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    net_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'calculated'"))
    journal_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PayrollLineDetail(Base):
    __tablename__ = "payroll_line_detail"
    __table_args__ = (
        UniqueConstraint("tenant_id", "payroll_run_line_id", "payroll_component_id", name="uq_payroll_line_detail"),
        CheckConstraint("amount >= 0 AND (quantity IS NULL OR quantity >= 0) AND (rate IS NULL OR rate >= 0)", name="ck_payroll_detail_amount"),
        Index("ix_payroll_detail_line", "tenant_id", "payroll_run_line_id"),
        Index("ix_payroll_detail_component", "tenant_id", "payroll_component_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    payroll_run_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    payroll_component_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    rate: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    is_taxable_snapshot: Mapped[bool] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ExpenseCategory(Base):
    __tablename__ = "expense_category"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_expense_category_code"),
        UniqueConstraint("tenant_id", "id", name="uq_expense_category_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_expense_category_status"),
        Index("ix_expense_category_code", "tenant_id", "code"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    requires_receipt: Mapped[bool] = mapped_column(server_default=text("true"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmployeeExpense(Base):
    __tablename__ = "employee_expense"
    __table_args__ = (
        UniqueConstraint("tenant_id", "expense_number", name="uq_employee_expense_number"),
        UniqueConstraint("tenant_id", "id", name="uq_expense_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_expense_scope_id"),
        CheckConstraint("total_amount >= 0", name="ck_expense_amount"),
        CheckConstraint("status = 'draft' OR submitted_at IS NOT NULL", name="ck_expense_submit"),
        CheckConstraint(
            "status IN ('approved','reimbursed') OR (approved_by IS NULL AND approved_at IS NULL)",
            name="ck_expense_approve",
        ),
        CheckConstraint(
            "status <> 'reimbursed' OR (payment_id IS NOT NULL AND journal_entry_id IS NOT NULL)",
            name="ck_expense_reimburse",
        ),
        CheckConstraint(
            "status IN ('draft','submitted','approved','rejected','reimbursed','cancelled')", name="ck_expense_status"
        ),
        Index("ix_expense_employee", "tenant_id", "employee_id", "created_at"),
        Index("ix_expense_property", "tenant_id", "property_id", "status"),
        Index("ix_expense_payment", "tenant_id", "payment_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    employee_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    expense_number: Mapped[str] = mapped_column(String(60))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    approval_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmployeeExpenseLine(Base):
    __tablename__ = "employee_expense_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "expense_id", "line_no", name="uq_expense_line"),
        CheckConstraint("amount >= 0 AND tax_amount >= 0", name="ck_expense_line_amount"),
        CheckConstraint("tax_code_id IS NULL OR tax_rate IS NOT NULL", name="ck_expense_line_tax"),
        Index("ix_expense_line_expense", "tenant_id", "expense_id", "line_no"),
        Index("ix_expense_line_category", "tenant_id", "expense_category_id"),
        Index("ix_expense_line_tax_code", "tenant_id", "tax_code_id"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    expense_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    line_no: Mapped[int] = mapped_column(Integer)
    expense_category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    expense_date: Mapped[date] = mapped_column(Date)
    description: Mapped[str] = mapped_column(String(255))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    tax_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 6), nullable=True)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    receipt_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
