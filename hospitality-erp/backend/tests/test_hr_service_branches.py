"""Branch coverage for the HR leave and expense services.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.hr import (
    Employee,
    EmployeeExpense,
    ExpenseCategory,
    LeaveBalance,
    LeaveRequest,
    LeaveTransaction,
    LeaveType,
)
from app.models.identity import User
from app.models.organization import Organization, Property
from app.models.tenancy import Tenant
from app.services import hr as service
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"hrb-{suffix}", name="HR Branches", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"hrb-{suffix}@example.com", display_name="HR Branch User"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=user_id)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=user_id)
            session.add(prop)
            await session.flush()
            employee = Employee(
                tenant_id=tenant_id, employee_number="E-1", first_name="Ada", last_name="Staff",
                display_name="Ada Staff", hire_date=date(2026, 1, 1), created_by=user_id,
            )
            session.add(employee)
            await session.flush()
            leave_type = LeaveType(tenant_id=tenant_id, code="ANNUAL", name="Annual", created_by=user_id)
            category = ExpenseCategory(tenant_id=tenant_id, code="TRAVEL", name="Travel", created_by=user_id)
            session.add_all([leave_type, category])
            await session.flush()
            balance = LeaveBalance(
                tenant_id=tenant_id, employee_id=employee.id, leave_type_id=leave_type.id, year=2026,
                opening_days=Decimal("1.00"), accrued_days=Decimal("0.00"), used_days=Decimal("0.00"),
                closing_days=Decimal("1.00"), created_by=user_id,
            )
            session.add(balance)
            await session.flush()
            big = LeaveRequest(
                tenant_id=tenant_id, employee_id=employee.id, leave_type_id=leave_type.id, request_number="LR-BIG",
                start_date=date(2026, 12, 21), end_date=date(2026, 12, 22), days_requested=Decimal("2.00"),
                status="submitted", requested_by=user_id,
            )
            small = LeaveRequest(
                tenant_id=tenant_id, employee_id=employee.id, leave_type_id=leave_type.id, request_number="LR-SMALL",
                start_date=date(2026, 12, 28), end_date=date(2026, 12, 28), days_requested=Decimal("1.00"),
                status="submitted", requested_by=user_id,
            )
            draft = LeaveRequest(
                tenant_id=tenant_id, employee_id=employee.id, leave_type_id=leave_type.id, request_number="LR-DRAFT",
                start_date=date(2027, 1, 4), end_date=date(2027, 1, 4), days_requested=Decimal("1.00"),
                status="draft", requested_by=user_id,
            )
            expense = EmployeeExpense(
                tenant_id=tenant_id, property_id=prop.id, employee_id=employee.id, expense_number="EXP-1",
                total_amount=Decimal("10.00"), status="draft", created_by=user_id,
            )
            session.add_all([big, small, draft, expense])
            await session.flush()
            big_id, small_id, draft_id, expense_id = big.id, small.id, draft.id, expense.id

        async with tenant_session(tenant_id) as session:
            with pytest.raises(service.HrError):
                await service.approve_leave_request(session, request_id=big_id, approver_id=user_id, decision="approved")
            with pytest.raises(service.HrError):
                await service.approve_leave_request(session, request_id=small_id, approver_id=user_id, decision="rejected")
            with pytest.raises(service.HrError):
                await service.approve_leave_request(session, request_id=small_id, approver_id=user_id, decision="maybe")
            approved = await service.approve_leave_request(session, request_id=small_id, approver_id=user_id, decision="approved")
            assert approved.status == "approved"
            with pytest.raises(service.HrError):
                await service.approve_leave_request(session, request_id=small_id, approver_id=user_id, decision="approved")
            submitted = await service.submit_leave_request(session, request_id=draft_id)
            assert submitted.status == "submitted"
            with pytest.raises(service.HrError):
                await service.submit_leave_request(session, request_id=draft_id)

        async with tenant_session(tenant_id) as session:
            used = (await session.execute(text("SELECT used_days, closing_days FROM hr.leave_balance"))).one()
            assert used.used_days == Decimal("1.00")
            assert used.closing_days == Decimal("0.00")
            transactions = (await session.execute(text("SELECT count(*) FROM hr.leave_transaction"))).scalar_one()
            assert transactions == 1

        async with tenant_session(tenant_id) as session:
            submitted_expense = await service.submit_expense(session, expense_id=expense_id)
            assert submitted_expense.status == "submitted"
            assert submitted_expense.submitted_at is not None
            with pytest.raises(service.HrError):
                await service.submit_expense(session, expense_id=expense_id)
            approved_expense = await service.approve_expense(session, expense_id=expense_id, approver_id=user_id)
            assert approved_expense.status == "approved"
            with pytest.raises(service.HrError):
                await service.approve_expense(session, expense_id=expense_id, approver_id=user_id)

        async with tenant_session(tenant_id) as session:
            other = EmployeeExpense(
                tenant_id=tenant_id, property_id=prop.id, employee_id=employee.id, expense_number="EXP-2",
                total_amount=Decimal("5.00"), status="submitted", submitted_at=datetime.now(timezone.utc), created_by=user_id,
            )
            session.add(other)
            await session.flush()
            with pytest.raises(service.HrError):
                await service.reimburse_expense(session, expense_id=other.id, payment_id=uuid.uuid4(), journal_entry_id=uuid.uuid4())
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (LeaveTransaction, LeaveRequest, LeaveBalance, LeaveType, EmployeeExpense, ExpenseCategory, Employee):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
            await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == user_id))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_hr_service_branches() -> None:
    asyncio.run(_run())
