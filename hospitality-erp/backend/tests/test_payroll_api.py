"""API tests for payroll calculation, approval and Finance posting.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.finance import Account, AccountingBook, FinancialPeriod, JournalEntry, JournalLine, Payment
from app.models.hr import (
    AttendanceRecord,
    Employee,
    EmployeeCompensation,
    EmployeeExpense,
    EmploymentContract,
    ExpenseCategory,
    LeaveBalance,
    LeaveRequest,
    LeaveTransaction,
    LeaveType,
    PayrollComponent,
    PayrollLineDetail,
    PayrollRun,
    PayrollRunLine,
    Position,
    Shift,
)
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    SensitiveActionApproval,
    TenantMembership,
    TenantMembershipRole,
    User,
)
from app.models.organization import LegalEntity, Organization, Property
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "hr.payroll.read",
    "hr.payroll.create",
    "hr.payroll.calculate",
    "hr.payroll.approve",
    "finance.payroll.post",
    "hr.leave.request",
    "hr.leave.approve",
    "hr.expense.create",
    "hr.expense.approve",
    "finance.expense.pay",
    "hr.leave_type.read",
    "hr.leave_type.create",
    "hr.shift.read",
    "hr.shift.create",
    "hr.attendance.record",
    "hr.position.read",
    "hr.position.create",
    "hr.contract.read",
    "hr.contract.create",
    "hr.employee.read",
    "hr.employee.create",
    "hr.leave.read",
]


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
        session.add(Tenant(id=tenant_id, code=f"payapi-{suffix}", name="Payroll API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"payapi-{suffix}@example.com", display_name="Payroll User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for(code))
                session.add(row)
                await session.flush()
                existing = row.id
            permission_ids.append(existing)
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=user_id)
            session.add(org)
            await session.flush()
            entity = LegalEntity(tenant_id=tenant_id, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=user_id)
            session.add(entity)
            await session.flush()
            book = AccountingBook(tenant_id=tenant_id, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=user_id)
            session.add(book)
            await session.flush()
            period = FinancialPeriod(tenant_id=tenant_id, accounting_book_id=book.id, year=2026, month=12, start_date=date(2026, 12, 1), end_date=date(2026, 12, 31))
            expense = Account(tenant_id=tenant_id, code="6000", name="Salaries", account_type="expense", created_by=user_id)
            payable = Account(tenant_id=tenant_id, code="2100", name="Payroll payable", account_type="liability", created_by=user_id)
            hr_property = Property(tenant_id=tenant_id, organization_id=org.id, code="HRP", name="HR Property", property_type="hotel", created_by=user_id)
            session.add(hr_property)
            await session.flush()
            employee = Employee(
                tenant_id=tenant_id,
                employee_number="E-1",
                first_name="Ada",
                last_name="Staff",
                display_name="Ada Staff",
                hire_date=date(2026, 1, 1),
                created_by=user_id,
            )
            session.add_all([period, expense, payable, employee])
            await session.flush()
            contract = EmploymentContract(
                tenant_id=tenant_id,
                employee_id=employee.id,
                contract_number="C-1",
                contract_type="full_time",
                start_date=date(2026, 1, 1),
                base_salary_amount=Decimal("3000.0000"),
                pay_frequency="monthly",
                status="active",
                created_by=user_id,
            )
            component = PayrollComponent(tenant_id=tenant_id, code="ALLOW", name="Allowance", component_type="earning", calculation_type="fixed", created_by=user_id)
            session.add_all([contract, component])
            await session.flush()
            session.add(
                EmployeeCompensation(
                    tenant_id=tenant_id,
                    employee_id=employee.id,
                    payroll_component_id=component.id,
                    amount=Decimal("100.0000"),
                    effective_from=date(2026, 1, 1),
                    created_by=user_id,
                )
            )
            leave_type = LeaveType(tenant_id=tenant_id, code="ANNUAL", name="Annual", created_by=user_id)
            expense_category = ExpenseCategory(tenant_id=tenant_id, code="TRAVEL", name="Travel", created_by=user_id)
            session.add_all([leave_type, expense_category])
            await session.flush()
            leave_balance = LeaveBalance(
                tenant_id=tenant_id,
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                year=2026,
                opening_days=Decimal("10.00"),
                accrued_days=Decimal("0.00"),
                used_days=Decimal("0.00"),
                closing_days=Decimal("10.00"),
                created_by=user_id,
            )
            session.add(leave_balance)
            await session.flush()
            leave_request = LeaveRequest(
                tenant_id=tenant_id,
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                request_number="LR-1",
                start_date=date(2026, 12, 21),
                end_date=date(2026, 12, 22),
                days_requested=Decimal("2.00"),
                status="submitted",
                requested_by=user_id,
            )
            rejected_request = LeaveRequest(
                tenant_id=tenant_id,
                employee_id=employee.id,
                leave_type_id=leave_type.id,
                request_number="LR-2",
                start_date=date(2026, 12, 28),
                end_date=date(2026, 12, 29),
                days_requested=Decimal("2.00"),
                status="submitted",
                requested_by=user_id,
            )
            expense_claim = EmployeeExpense(
                tenant_id=tenant_id,
                property_id=hr_property.id,
                employee_id=employee.id,
                expense_number="EXP-1",
                submitted_at=datetime.now(timezone.utc),
                total_amount=Decimal("50.0000"),
                status="submitted",
                created_by=user_id,
            )
            session.add_all([leave_request, rejected_request, expense_claim])
            await session.flush()
            leave_request_id, rejected_request_id, expense_claim_id = leave_request.id, rejected_request.id, expense_claim.id
            role = Role(tenant_id=tenant_id, code="payroll", name="Payroll", created_by=user_id)
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add_all([role, membership])
            await session.flush()
            for permission_id in permission_ids:
                session.add(RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission_id, created_by=user_id))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            entity_id, book_id, period_id, expense_id, payable_id = entity.id, book.id, period.id, expense.id, payable.id
            employee_id = employee.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            run = await client.post(
                "/api/v1/payroll-runs",
                json={
                    "legal_entity_id": str(entity_id),
                    "accounting_book_id": str(book_id),
                    "financial_period_id": str(period_id),
                    "period_start": "2026-12-01",
                    "period_end": "2026-12-31",
                },
                headers=headers,
            )
            assert run.status_code == 201
            run_id = run.json()["id"]

            runs = await client.get("/api/v1/payroll-runs", headers=headers)
            assert runs.status_code == 200
            assert len(runs.json()) == 1

            calculated = await client.post(f"/api/v1/payroll-runs/{run_id}/calculate", headers=headers)
            assert calculated.status_code == 200
            assert calculated.json()["total_gross"] == "3100.0000"
            assert calculated.json()["total_deductions"] == "0.0000"
            assert calculated.json()["total_net"] == "3100.0000"

            early_post = await client.post(
                f"/api/v1/payroll-runs/{run_id}/post", json={"journal_entry_id": str(uuid.uuid4())}, headers=headers
            )
            assert early_post.status_code == 409

            approved = await client.post(f"/api/v1/payroll-runs/{run_id}/approve", headers=headers)
            assert approved.status_code == 200
            assert approved.json()["status"] == "approved"

            async with tenant_session(tenant_id) as session:
                entry = JournalEntry(
                    tenant_id=tenant_id,
                    accounting_book_id=book_id,
                    financial_period_id=period_id,
                    journal_number="JE-PAY-1",
                    posting_date=date(2026, 12, 31),
                    source_module="hr",
                    idempotency_key="payroll-1",
                    created_by=user_id,
                )
                session.add(entry)
                await session.flush()
                session.add_all(
                    [
                        JournalLine(tenant_id=tenant_id, accounting_book_id=book_id, journal_entry_id=entry.id, line_no=1, account_id=expense_id, debit_amount=Decimal("3100.0000")),
                        JournalLine(tenant_id=tenant_id, accounting_book_id=book_id, journal_entry_id=entry.id, line_no=2, account_id=payable_id, credit_amount=Decimal("3100.0000")),
                    ]
                )
                await session.flush()
                await session.execute(
                    text("UPDATE finance.journal_entry SET status = 'posted', posted_by = :u, posted_at = now() WHERE id = :id"),
                    {"u": user_id, "id": entry.id},
                )
                journal_id = entry.id

            posted = await client.post(
                f"/api/v1/payroll-runs/{run_id}/post", json={"journal_entry_id": str(journal_id)}, headers=headers
            )
            assert posted.status_code == 200
            assert posted.json()["status"] == "posted"

            employees = await client.get("/api/v1/employees", headers=headers)
            assert employees.status_code == 200
            assert len(employees.json()) == 1
            second_employee = await client.post(
                "/api/v1/employees",
                json={
                    "employee_number": "E-2",
                    "first_name": "Bob",
                    "last_name": "Staff",
                    "hire_date": "2027-01-01",
                    "property_id": str(hr_property.id),
                },
                headers=headers,
            )
            assert second_employee.status_code == 201
            duplicate_employee = await client.post(
                "/api/v1/employees",
                json={
                    "employee_number": "E-2",
                    "first_name": "Bob",
                    "last_name": "Staff",
                    "hire_date": "2027-01-01",
                },
                headers=headers,
            )
            assert duplicate_employee.status_code == 409
            all_employees = await client.get("/api/v1/employees", headers=headers)
            assert len(all_employees.json()) == 2

            contracts = await client.get(f"/api/v1/employees/{employee_id}/contracts", headers=headers)
            assert contracts.status_code == 200
            assert len(contracts.json()) == 1
            position = await client.post("/api/v1/positions", json={"code": "FD", "name": "Front Desk"}, headers=headers)
            assert position.status_code == 201
            duplicate_position = await client.post("/api/v1/positions", json={"code": "FD", "name": "Front Desk"}, headers=headers)
            assert duplicate_position.status_code == 409
            positions = await client.get("/api/v1/positions", headers=headers)
            assert len(positions.json()) == 1
            new_contract = await client.post(
                f"/api/v1/employees/{employee_id}/contracts",
                json={
                    "contract_number": "C-API",
                    "start_date": "2027-01-01",
                    "base_salary_amount": "1000.0000",
                    "position_id": position.json()["id"],
                },
                headers=headers,
            )
            assert new_contract.status_code == 201
            assert new_contract.json()["status"] == "draft"
            second_active = await client.post(
                f"/api/v1/employees/{employee_id}/contracts",
                json={
                    "contract_number": "C-ACTIVE",
                    "start_date": "2027-02-01",
                    "base_salary_amount": "1000.0000",
                    "status": "active",
                },
                headers=headers,
            )
            assert second_active.status_code == 409

            components = await client.get("/api/v1/payroll-components", headers=headers)
            assert components.status_code == 200
            assert len(components.json()) == 1
            new_component = await client.post(
                "/api/v1/payroll-components",
                json={"code": "BONUS", "name": "Bonus", "component_type": "earning"},
                headers=headers,
            )
            assert new_component.status_code == 201
            duplicate_component = await client.post(
                "/api/v1/payroll-components",
                json={"code": "BONUS", "name": "Bonus", "component_type": "earning"},
                headers=headers,
            )
            assert duplicate_component.status_code == 409
            compensation = await client.post(
                f"/api/v1/employees/{employee_id}/compensation",
                json={"payroll_component_id": new_component.json()["id"], "effective_from": "2027-01-01", "amount": "50.0000"},
                headers=headers,
            )
            assert compensation.status_code == 201
            invalid_compensation = await client.post(
                f"/api/v1/employees/{employee_id}/compensation",
                json={"payroll_component_id": new_component.json()["id"], "effective_from": "2027-02-01"},
                headers=headers,
            )
            assert invalid_compensation.status_code == 409
            compensation_list = await client.get(f"/api/v1/employees/{employee_id}/compensation", headers=headers)
            assert len(compensation_list.json()) == 2

            shifts = await client.get("/api/v1/shifts", headers=headers)
            assert shifts.status_code == 200
            assert shifts.json() == []
            new_shift = await client.post(
                "/api/v1/shifts",
                json={"property_id": str(hr_property.id), "code": "AM", "name": "Morning", "start_time": "07:00", "end_time": "15:00"},
                headers=headers,
            )
            assert new_shift.status_code == 201
            shift_id = new_shift.json()["id"]
            clock_in = await client.post(
                "/api/v1/attendance/clock-in",
                json={"property_id": str(hr_property.id), "employee_id": str(employee_id), "shift_id": shift_id},
                headers=headers,
            )
            assert clock_in.status_code == 201
            attendance_id = clock_in.json()["id"]
            clock_out = await client.post(f"/api/v1/attendance/{attendance_id}/clock-out", headers=headers)
            assert clock_out.status_code == 200
            assert clock_out.json()["status"] == "completed"
            clock_out_again = await client.post(f"/api/v1/attendance/{attendance_id}/clock-out", headers=headers)
            assert clock_out_again.status_code == 409

            leave_balances = await client.get(f"/api/v1/employees/{employee_id}/leave-balances", headers=headers)
            assert leave_balances.status_code == 200
            assert len(leave_balances.json()) == 1

            leave_types = await client.get("/api/v1/leave-types", headers=headers)
            assert leave_types.status_code == 200
            assert len(leave_types.json()) == 1
            new_leave_type = await client.post("/api/v1/leave-types", json={"code": "SICK", "name": "Sick"}, headers=headers)
            assert new_leave_type.status_code == 201
            duplicate_leave_type = await client.post("/api/v1/leave-types", json={"code": "SICK", "name": "Sick"}, headers=headers)
            assert duplicate_leave_type.status_code == 409

            leave = await client.post(
                f"/api/v1/leave-requests/{leave_request_id}/approve", json={"decision": "approved"}, headers=headers
            )
            assert leave.status_code == 200
            assert leave.json()["status"] == "approved"
            no_reason = await client.post(
                f"/api/v1/leave-requests/{rejected_request_id}/approve", json={"decision": "rejected"}, headers=headers
            )
            assert no_reason.status_code == 409
            rejected = await client.post(
                f"/api/v1/leave-requests/{rejected_request_id}/approve",
                json={"decision": "rejected", "rejection_reason": "Peak season"},
                headers=headers,
            )
            assert rejected.status_code == 200
            assert rejected.json()["status"] == "rejected"

            expense_approve = await client.post(f"/api/v1/employee-expenses/{expense_claim_id}/approve", headers=headers)
            assert expense_approve.status_code == 200

            async with tenant_session(tenant_id) as session:
                payment = Payment(
                    tenant_id=tenant_id,
                    payment_type="ap",
                    direction="outbound",
                    legal_entity_id=entity_id,
                    amount=Decimal("50.0000"),
                    paid_at=datetime.now(timezone.utc),
                    status="approved",
                    source_module="test",
                    idempotency_key="hr-exp-1",
                    created_by=user_id,
                )
                session.add(payment)
                await session.flush()
                payment_id = payment.id

            reimburse = await client.post(
                f"/api/v1/employee-expenses/{expense_claim_id}/reimburse",
                json={"payment_id": str(payment_id), "journal_entry_id": str(journal_id)},
                headers=headers,
            )
            assert reimburse.status_code == 200
            reimburse_again = await client.post(
                f"/api/v1/employee-expenses/{expense_claim_id}/reimburse",
                json={"payment_id": str(payment_id), "journal_entry_id": str(journal_id)},
                headers=headers,
            )
            assert reimburse_again.status_code == 409

        async with tenant_session(tenant_id) as session:
            balance = (await session.execute(text("SELECT used_days, closing_days FROM hr.leave_balance"))).one()
            assert balance.used_days == Decimal("2.00")
            assert balance.closing_days == Decimal("8.00")
            transactions = (await session.execute(text("SELECT count(*) FROM hr.leave_transaction"))).scalar_one()
            assert transactions == 1
            expense_status = (await session.execute(text("SELECT status FROM hr.employee_expense"))).scalar_one()
            assert expense_status == "reimbursed"
            lines = (await session.execute(text("SELECT count(*) FROM hr.payroll_run_line"))).scalar_one()
            assert lines == 1
            details = (await session.execute(text("SELECT count(*) FROM hr.payroll_line_detail"))).scalar_one()
            assert details == 1
    finally:
        async with tenant_session(tenant_id) as session:
            await session.execute(text("ALTER TABLE finance.journal_entry DISABLE TRIGGER trg_journal_entry_immutable"))
            await session.execute(text("ALTER TABLE finance.journal_line DISABLE TRIGGER trg_journal_line_immutable"))
            for model in (EmployeeCompensation, AttendanceRecord, Shift, LeaveTransaction, LeaveRequest, LeaveBalance, LeaveType, EmployeeExpense, ExpenseCategory, PayrollLineDetail, PayrollRunLine, PayrollRun, EmployeeCompensation, PayrollComponent, EmploymentContract, Position, Employee):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(JournalLine).where(JournalLine.tenant_id == tenant_id))
            await session.execute(delete(JournalEntry).where(JournalEntry.tenant_id == tenant_id))
            await session.execute(text("ALTER TABLE finance.journal_entry ENABLE TRIGGER trg_journal_entry_immutable"))
            await session.execute(text("ALTER TABLE finance.journal_line ENABLE TRIGGER trg_journal_line_immutable"))
            await session.execute(delete(Payment).where(Payment.tenant_id == tenant_id))
            await session.execute(delete(SensitiveActionApproval).where(SensitiveActionApproval.tenant_id == tenant_id))
            for model in (Account, FinancialPeriod, AccountingBook):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(LegalEntity).where(LegalEntity.tenant_id == tenant_id))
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


def test_payroll_api() -> None:
    asyncio.run(_run())
