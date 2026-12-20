"""HR leave and expense endpoints."""
import uuid
from datetime import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.hr import (
    Employee,
    EmployeeCompensation,
    EmploymentContract,
    LeaveBalance,
    LeaveType,
    PayrollComponent,
    Position,
    Shift,
)
from app.schemas.hr import (
    ClockIn,
    CompensationCreate,
    ContractCreate,
    EmployeeCreate,
    ExpenseReimburse,
    LeaveDecision,
    LeaveTypeCreate,
    PayrollComponentCreate,
    PositionCreate,
    ShiftCreate,
)
from app.services import hr as service

router = APIRouter(prefix="/api/v1", tags=["hr"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


@router.post("/leave-requests/{request_id}/submit")
async def submit_leave_request(
    request_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.leave.request"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.submit_leave_request(session, request_id=request_id)
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/leave-requests/{request_id}/approve")
async def approve_leave_request(
    request_id: uuid.UUID,
    payload: LeaveDecision,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.leave.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.approve_leave_request(
            session,
            request_id=request_id,
            approver_id=principal.user_id,
            decision=payload.decision,
            rejection_reason=payload.rejection_reason,
        )
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/employee-expenses/{expense_id}/submit")
async def submit_expense(
    expense_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.expense.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.submit_expense(session, expense_id=expense_id)
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/employee-expenses/{expense_id}/approve")
async def approve_expense(
    expense_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.expense.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.approve_expense(session, expense_id=expense_id, approver_id=principal.user_id)
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/employee-expenses/{expense_id}/reimburse")
async def reimburse_expense(
    expense_id: uuid.UUID,
    payload: ExpenseReimburse,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.expense.pay"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.reimburse_expense(
            session,
            expense_id=expense_id,
            payment_id=payload.payment_id,
            journal_entry_id=payload.journal_entry_id,
        )
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status, "payment_id": str(row.payment_id), "journal_entry_id": str(row.journal_entry_id)}


@router.get("/leave-types")
async def list_leave_types(
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.leave_type.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(LeaveType).order_by(LeaveType.code))).scalars().all()
    return [
        {"id": str(row.id), "code": row.code, "name": row.name, "is_paid": row.is_paid, "status": row.status}
        for row in rows
    ]


@router.post("/leave-types", status_code=status.HTTP_201_CREATED)
async def create_leave_type(
    payload: LeaveTypeCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.leave_type.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = LeaveType(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate leave type code")
    return {"id": str(row.id), "code": row.code}


@router.get("/shifts")
async def list_shifts(
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.shift.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Shift).order_by(Shift.code))).scalars().all()
    return [
        {
            "id": str(row.id),
            "code": row.code,
            "name": row.name,
            "start_time": row.start_time.isoformat(),
            "end_time": row.end_time.isoformat(),
            "status": row.status,
        }
        for row in rows
    ]


@router.post("/shifts", status_code=status.HTTP_201_CREATED)
async def create_shift(
    payload: ShiftCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.shift.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        start_time = time.fromisoformat(payload.start_time)
        end_time = time.fromisoformat(payload.end_time)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Times must be HH:MM[:SS]")
    row = Shift(
        tenant_id=principal.tenant_id,
        property_id=payload.property_id,
        department_id=payload.department_id,
        code=payload.code,
        name=payload.name,
        start_time=start_time,
        end_time=end_time,
        break_minutes=payload.break_minutes,
        grace_minutes=payload.grace_minutes,
        created_by=principal.user_id,
    )
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate shift code or invalid reference")
    return {"id": str(row.id), "code": row.code}


@router.post("/attendance/clock-in", status_code=status.HTTP_201_CREATED)
async def clock_in(
    payload: ClockIn,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.attendance.record"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.clock_in(
            session,
            tenant_id=principal.tenant_id,
            property_id=payload.property_id,
            employee_id=payload.employee_id,
            shift_id=payload.shift_id,
            created_by=principal.user_id,
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance already recorded for this day and shift")
    return {"id": str(row.id), "status": row.status, "clock_in_at": row.clock_in_at.isoformat() if row.clock_in_at else None}


@router.post("/attendance/{record_id}/clock-out")
async def clock_out(
    record_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.attendance.record"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.clock_out(session, record_id=record_id)
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {
        "id": str(row.id),
        "status": row.status,
        "hours_worked": str(row.hours_worked),
        "clock_out_at": row.clock_out_at.isoformat() if row.clock_out_at else None,
    }


@router.get("/positions")
async def list_positions(
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.position.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Position).order_by(Position.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "grade": r.grade, "status": r.status} for r in rows]


@router.post("/positions", status_code=status.HTTP_201_CREATED)
async def create_position(
    payload: PositionCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.position.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_position(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate position code")
    return {"id": str(row.id), "code": row.code}


@router.get("/employees/{employee_id}/contracts")
async def list_contracts(
    employee_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.contract.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(EmploymentContract)
            .where(EmploymentContract.employee_id == employee_id)
            .order_by(EmploymentContract.start_date.desc())
        )
    ).scalars().all()
    return [
        {"id": str(r.id), "contract_number": r.contract_number, "status": r.status, "base_salary_amount": str(r.base_salary_amount)}
        for r in rows
    ]


@router.post("/employees/{employee_id}/contracts", status_code=status.HTTP_201_CREATED)
async def create_contract(
    employee_id: uuid.UUID,
    payload: ContractCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.contract.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_contract(
            session,
            tenant_id=principal.tenant_id,
            employee_id=employee_id,
            created_by=principal.user_id,
            status_value=payload.status,
            **payload.model_dump(exclude={"status"}),
        )
    except service.HrError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate contract number or a second active contract")
    return {"id": str(row.id), "contract_number": row.contract_number, "status": row.status}


@router.get("/payroll-components")
async def list_payroll_components(
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(PayrollComponent).order_by(PayrollComponent.code))).scalars().all()
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "component_type": r.component_type, "status": r.status}
        for r in rows
    ]


@router.post("/payroll-components", status_code=status.HTTP_201_CREATED)
async def create_payroll_component(
    payload: PayrollComponentCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_payroll_component(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate component code")
    return {"id": str(row.id), "code": row.code}


@router.get("/employees/{employee_id}/compensation")
async def list_compensation(
    employee_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(EmployeeCompensation)
            .where(EmployeeCompensation.employee_id == employee_id)
            .order_by(EmployeeCompensation.effective_from.desc())
        )
    ).scalars().all()
    return [
        {"id": str(r.id), "payroll_component_id": str(r.payroll_component_id), "amount": str(r.amount) if r.amount is not None else None, "percentage": str(r.percentage) if r.percentage is not None else None, "effective_from": r.effective_from.isoformat()}
        for r in rows
    ]


@router.post("/employees/{employee_id}/compensation", status_code=status.HTTP_201_CREATED)
async def create_compensation(
    employee_id: uuid.UUID,
    payload: CompensationCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_compensation(
            session, tenant_id=principal.tenant_id, employee_id=employee_id, created_by=principal.user_id, **payload.model_dump()
        )
    except service.HrError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate compensation or invalid reference")
    return {"id": str(row.id)}


@router.get("/employees/{employee_id}/leave-balances")
async def list_leave_balances(
    employee_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.leave.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(LeaveBalance).where(LeaveBalance.employee_id == employee_id).order_by(LeaveBalance.year.desc())
        )
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "leave_type_id": str(r.leave_type_id),
            "year": r.year,
            "opening_days": str(r.opening_days),
            "accrued_days": str(r.accrued_days),
            "used_days": str(r.used_days),
            "closing_days": str(r.closing_days),
        }
        for r in rows
    ]


@router.get("/employees")
async def list_employees(
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.employee.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Employee).order_by(Employee.employee_number))).scalars().all()
    return [
        {
            "id": str(r.id),
            "employee_number": r.employee_number,
            "display_name": r.display_name,
            "status": r.status,
            "property_id": str(r.property_id) if r.property_id else None,
        }
        for r in rows
    ]


@router.post("/employees", status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: EmployeeCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.employee.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_employee(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate employee number or work email")
    return {"id": str(row.id), "employee_number": row.employee_number, "status": row.status}
