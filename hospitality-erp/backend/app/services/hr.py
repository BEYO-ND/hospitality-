"""HR leave and expense services (DB-12)."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hr import (
    AttendanceRecord,
    Employee,
    EmployeeCompensation,
    EmployeeExpense,
    EmploymentContract,
    LeaveBalance,
    LeaveRequest,
    LeaveTransaction,
    PayrollComponent,
    Position,
)


class HrError(Exception):
    """Base class for HR workflow failures."""


async def submit_leave_request(session: AsyncSession, *, request_id: uuid.UUID) -> LeaveRequest:
    request = await session.get(LeaveRequest, request_id)
    if request is None:
        raise LookupError("Leave request not found")
    if request.status != "draft":
        raise HrError("Only a draft leave request can be submitted")
    request.status = "submitted"
    await session.flush()
    return request


async def approve_leave_request(
    session: AsyncSession,
    *,
    request_id: uuid.UUID,
    approver_id: uuid.UUID,
    decision: str,
    rejection_reason: str | None = None,
) -> LeaveRequest:
    request = await session.get(LeaveRequest, request_id)
    if request is None:
        raise LookupError("Leave request not found")
    if request.status != "submitted":
        raise HrError("Only a submitted leave request can be decided")
    now = datetime.now(timezone.utc)
    if decision == "rejected":
        if not rejection_reason:
            raise HrError("A rejection reason is required")
        request.status = "rejected"
        request.approved_by = approver_id
        request.approved_at = now
        request.rejection_reason = rejection_reason
        await session.flush()
        return request
    if decision != "approved":
        raise HrError("Decision must be approved or rejected")

    balance = (
        await session.execute(
            select(LeaveBalance).where(
                LeaveBalance.tenant_id == request.tenant_id,
                LeaveBalance.employee_id == request.employee_id,
                LeaveBalance.leave_type_id == request.leave_type_id,
                LeaveBalance.year == request.start_date.year,
            )
        )
    ).scalars().first()
    if balance is None:
        raise HrError("No leave balance for the request year")
    if balance.closing_days < request.days_requested:
        raise HrError("Insufficient leave balance")

    request.status = "approved"
    request.approved_by = approver_id
    request.approved_at = now
    session.add(
        LeaveTransaction(
            tenant_id=request.tenant_id,
            employee_id=request.employee_id,
            leave_type_id=request.leave_type_id,
            leave_request_id=request.id,
            leave_balance_id=balance.id,
            transaction_type="usage",
            days=-request.days_requested,
            transaction_date=request.start_date,
            year=request.start_date.year,
            reference=f"leave:{request.request_number}",
            created_by=approver_id,
        )
    )
    balance.used_days += request.days_requested
    balance.closing_days = balance.opening_days + balance.accrued_days - balance.used_days
    await session.flush()
    return request


async def submit_expense(session: AsyncSession, *, expense_id: uuid.UUID) -> EmployeeExpense:
    expense = await session.get(EmployeeExpense, expense_id)
    if expense is None:
        raise LookupError("Expense claim not found")
    if expense.status != "draft":
        raise HrError("Only a draft claim can be submitted")
    expense.status = "submitted"
    expense.submitted_at = expense.submitted_at or datetime.now(timezone.utc)
    await session.flush()
    return expense


async def approve_expense(
    session: AsyncSession, *, expense_id: uuid.UUID, approver_id: uuid.UUID
) -> EmployeeExpense:
    expense = await session.get(EmployeeExpense, expense_id)
    if expense is None:
        raise LookupError("Expense claim not found")
    if expense.status != "submitted":
        raise HrError("Only a submitted claim can be approved")
    expense.status = "approved"
    expense.approved_by = approver_id
    expense.approved_at = datetime.now(timezone.utc)
    await session.flush()
    return expense


async def reimburse_expense(
    session: AsyncSession,
    *,
    expense_id: uuid.UUID,
    payment_id: uuid.UUID,
    journal_entry_id: uuid.UUID,
) -> EmployeeExpense:
    expense = await session.get(EmployeeExpense, expense_id)
    if expense is None:
        raise LookupError("Expense claim not found")
    if expense.status != "approved":
        raise HrError("Only an approved claim can be reimbursed")
    expense.payment_id = payment_id
    expense.journal_entry_id = journal_entry_id
    expense.status = "reimbursed"
    await session.flush()
    return expense


async def clock_in(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    employee_id: uuid.UUID,
    created_by: uuid.UUID,
    shift_id: uuid.UUID | None = None,
    work_date=None,
) -> AttendanceRecord:
    from datetime import date

    row = AttendanceRecord(
        tenant_id=tenant_id,
        property_id=property_id,
        employee_id=employee_id,
        shift_id=shift_id,
        work_date=work_date or date.today(),
        clock_in_at=datetime.now(timezone.utc),
        status="open",
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def clock_out(session: AsyncSession, *, record_id: uuid.UUID) -> AttendanceRecord:
    row = await session.get(AttendanceRecord, record_id)
    if row is None:
        raise LookupError("Attendance record not found")
    if row.status != "open" or row.clock_in_at is None:
        raise HrError("Only an open attendance record can be completed")
    row.clock_out_at = datetime.now(timezone.utc)
    worked = (row.clock_out_at - row.clock_in_at).total_seconds() / 3600
    row.hours_worked = max(Decimal("0"), Decimal(str(worked)) - (row.break_minutes / Decimal("60"))).quantize(Decimal("0.01"))
    row.status = "completed"
    await session.flush()
    return row


async def create_position(
    session: AsyncSession, *, tenant_id: uuid.UUID, code: str, name: str, created_by: uuid.UUID, grade: str | None = None
) -> Position:
    row = Position(tenant_id=tenant_id, code=code, name=name, grade=grade, created_by=created_by)
    session.add(row)
    await session.flush()
    return row


async def create_contract(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    employee_id: uuid.UUID,
    contract_number: str,
    contract_type: str,
    start_date,
    base_salary_amount: Decimal,
    pay_frequency: str,
    created_by: uuid.UUID,
    position_id: uuid.UUID | None = None,
    end_date=None,
    work_hours_per_week: Decimal | None = None,
    status_value: str = "draft",
) -> EmploymentContract:
    if end_date is not None and end_date < start_date:
        raise HrError("end_date must not be before start_date")
    row = EmploymentContract(
        tenant_id=tenant_id,
        employee_id=employee_id,
        contract_number=contract_number,
        position_id=position_id,
        contract_type=contract_type,
        start_date=start_date,
        end_date=end_date,
        work_hours_per_week=work_hours_per_week,
        base_salary_amount=base_salary_amount,
        pay_frequency=pay_frequency,
        status=status_value,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def create_payroll_component(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    code: str,
    name: str,
    component_type: str,
    calculation_type: str,
    created_by: uuid.UUID,
    is_taxable: bool = True,
) -> PayrollComponent:
    row = PayrollComponent(
        tenant_id=tenant_id,
        code=code,
        name=name,
        component_type=component_type,
        calculation_type=calculation_type,
        is_taxable=is_taxable,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def create_compensation(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    employee_id: uuid.UUID,
    payroll_component_id: uuid.UUID,
    effective_from,
    created_by: uuid.UUID,
    amount: Decimal | None = None,
    percentage: Decimal | None = None,
    effective_to=None,
) -> EmployeeCompensation:
    if (amount is None) == (percentage is None):
        raise HrError("Exactly one of amount or percentage is required")
    row = EmployeeCompensation(
        tenant_id=tenant_id,
        employee_id=employee_id,
        payroll_component_id=payroll_component_id,
        amount=amount,
        percentage=percentage,
        effective_from=effective_from,
        effective_to=effective_to,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def create_employee(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    employee_number: str,
    first_name: str,
    last_name: str,
    hire_date,
    created_by: uuid.UUID,
    display_name: str | None = None,
    property_id: uuid.UUID | None = None,
    department_id: uuid.UUID | None = None,
    work_email: str | None = None,
) -> Employee:
    row = Employee(
        tenant_id=tenant_id,
        employee_number=employee_number,
        first_name=first_name,
        last_name=last_name,
        display_name=display_name or f"{first_name} {last_name}".strip(),
        property_id=property_id,
        department_id=department_id,
        work_email=work_email,
        hire_date=hire_date,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row
