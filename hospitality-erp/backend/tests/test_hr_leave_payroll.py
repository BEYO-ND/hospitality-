"""Integration test: HR leave, payroll and employee expenses.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.finance import AccountingBook, FinancialPeriod, TaxCode
from app.models.hr import (
    Employee,
    EmployeeExpense,
    EmployeeExpenseLine,
    ExpenseCategory,
    LeaveBalance,
    LeaveRequest,
    LeaveTransaction,
    LeaveType,
    PayrollComponent,
    PayrollLineDetail,
    PayrollRun,
    PayrollRunLine,
)
from app.models.identity import User
from app.models.organization import LegalEntity, Organization, Property
from app.models.tenancy import Tenant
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
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"hrl-one-{suffix}", name="HRL One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"hrl-two-{suffix}", name="HRL Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"hrl-{suffix}@example.com", display_name="HRL User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            employee = Employee(
                tenant_id=t1,
                property_id=prop.id,
                employee_number="E-1",
                first_name="Ada",
                last_name="Staff",
                display_name="Ada Staff",
                hire_date=date(2026, 1, 1),
                created_by=u1,
            )
            session.add(employee)
            await session.flush()
            leave_type = LeaveType(tenant_id=t1, code="ANNUAL", name="Annual", created_by=u1)
            session.add(leave_type)
            await session.flush()
            balance = LeaveBalance(
                tenant_id=t1,
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                year=2026,
                opening_days=Decimal("10.00"),
                accrued_days=Decimal("2.00"),
                used_days=Decimal("3.00"),
                closing_days=Decimal("9.00"),
                created_by=u1,
            )
            session.add(balance)
            await session.flush()
            request = LeaveRequest(
                tenant_id=t1,
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                request_number="LR-1",
                start_date=date(2026, 12, 21),
                end_date=date(2026, 12, 22),
                days_requested=Decimal("2.00"),
                status="approved",
                requested_by=u1,
                approved_by=u1,
                approved_at=None,
            )
            session.add(request)
            await session.flush()
            session.add(
                LeaveTransaction(
                    tenant_id=t1,
                    employee_id=employee.id,
                    leave_type_id=leave_type.id,
                    leave_request_id=request.id,
                    leave_balance_id=balance.id,
                    transaction_type="usage",
                    days=Decimal("-2.00"),
                    transaction_date=date(2026, 12, 21),
                    year=2026,
                    created_by=u1,
                )
            )
            component = PayrollComponent(tenant_id=t1, code="BASE", name="Base", component_type="earning", calculation_type="fixed", created_by=u1)
            session.add(component)
            await session.flush()
            run = PayrollRun(
                tenant_id=t1,
                legal_entity_id=uuid.uuid4(),
                accounting_book_id=uuid.uuid4(),
                financial_period_id=uuid.uuid4(),
                run_number="PR-1",
                run_type="regular",
                period_start=date(2026, 12, 1),
                period_end=date(2026, 12, 31),
                total_gross=Decimal("1000.00"),
                total_deductions=Decimal("100.00"),
                total_net=Decimal("900.00"),
                created_by=u1,
            )
            # These composite FKs need real rows; create entity/book/period.
            entity = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=u1)
            session.add(entity)
            await session.flush()
            book = AccountingBook(tenant_id=t1, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=u1)
            session.add(book)
            await session.flush()
            period = FinancialPeriod(tenant_id=t1, accounting_book_id=book.id, year=2026, month=12, start_date=date(2026, 12, 1), end_date=date(2026, 12, 31))
            session.add(period)
            await session.flush()
            run.legal_entity_id = entity.id
            run.accounting_book_id = book.id
            run.financial_period_id = period.id
            session.add(run)
            await session.flush()
            line = PayrollRunLine(
                tenant_id=t1,
                property_id=prop.id,
                payroll_run_id=run.id,
                employee_id=employee.id,
                gross_amount=Decimal("1000.00"),
                deductions_amount=Decimal("100.00"),
                net_amount=Decimal("900.00"),
                created_by=u1,
            )
            session.add(line)
            await session.flush()
            session.add(
                PayrollLineDetail(
                    tenant_id=t1,
                    payroll_run_line_id=line.id,
                    payroll_component_id=component.id,
                    amount=Decimal("1000.00"),
                    is_taxable_snapshot=True,
                )
            )
            category = ExpenseCategory(tenant_id=t1, code="TRAVEL", name="Travel", created_by=u1)
            session.add(category)
            await session.flush()
            tax = TaxCode(tenant_id=t1, code="VAT", name="VAT")
            session.add(tax)
            await session.flush()
            expense = EmployeeExpense(
                tenant_id=t1,
                property_id=prop.id,
                employee_id=employee.id,
                expense_number="EXP-1",
                total_amount=Decimal("50.00"),
                status="draft",
                created_by=u1,
            )
            session.add(expense)
            await session.flush()
            session.add(
                EmployeeExpenseLine(
                    tenant_id=t1,
                    property_id=prop.id,
                    expense_id=expense.id,
                    line_no=1,
                    expense_category_id=category.id,
                    expense_date=date(2026, 12, 17),
                    description="Taxi",
                    amount=Decimal("50.00"),
                    tax_code_id=tax.id,
                    tax_rate=Decimal("0.100000"),
                )
            )
            _run_id, line_id, component_id, expense_id, category_id = run.id, line.id, component.id, expense.id, category.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    LeaveBalance(
                        tenant_id=t1,
                        employee_id=employee.id,
                        leave_type_id=leave_type.id,
                        year=2026,
                        opening_days=Decimal("1.00"),
                        accrued_days=Decimal("0.00"),
                        used_days=Decimal("0.00"),
                        closing_days=Decimal("5.00"),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PayrollLineDetail(
                        tenant_id=t1,
                        payroll_run_line_id=line_id,
                        payroll_component_id=component_id,
                        amount=Decimal("1.00"),
                        is_taxable_snapshot=True,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    EmployeeExpenseLine(
                        tenant_id=t1,
                        property_id=prop.id,
                        expense_id=expense_id,
                        line_no=1,
                        expense_category_id=category_id,
                        expense_date=date(2026, 12, 17),
                        description="Duplicate",
                        amount=Decimal("1.00"),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            balances = (await session.execute(text("SELECT count(*) FROM hr.leave_balance"))).scalar_one()
            assert balances == 1
            details = (await session.execute(text("SELECT count(*) FROM hr.payroll_line_detail"))).scalar_one()
            assert details == 1

        async with tenant_session(t2) as session:
            runs = (await session.execute(text("SELECT count(*) FROM hr.payroll_run"))).scalar_one()
            assert runs == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (
                    EmployeeExpenseLine,
                    EmployeeExpense,
                    ExpenseCategory,
                    PayrollLineDetail,
                    PayrollRunLine,
                    PayrollRun,
                    PayrollComponent,
                    LeaveTransaction,
                    LeaveRequest,
                    LeaveBalance,
                    LeaveType,
                ):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(TaxCode).where(TaxCode.tenant_id == tenant_id))
                await session.execute(delete(FinancialPeriod).where(FinancialPeriod.tenant_id == tenant_id))
                await session.execute(delete(AccountingBook).where(AccountingBook.tenant_id == tenant_id))
                await session.execute(delete(LegalEntity).where(LegalEntity.tenant_id == tenant_id))
                await session.execute(delete(Employee).where(Employee.tenant_id == tenant_id))
                await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
                await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == u1))
            await session.execute(delete(Tenant).where(Tenant.id.in_([t1, t2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_hr_leave_payroll_expenses() -> None:
    asyncio.run(_run())
