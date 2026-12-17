"""Integration test: HR foundation.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, time, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.hr import (
    AttendanceRecord,
    Employee,
    EmployeeAssignment,
    EmploymentContract,
    Position,
    Shift,
    ShiftAssignment,
)
from app.models.identity import User
from app.models.organization import Department, Organization, Property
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
        session.add(Tenant(id=t1, code=f"hr-one-{suffix}", name="HR One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"hr-two-{suffix}", name="HR Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"hr-{suffix}@example.com", display_name="HR User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            dept = Department(tenant_id=t1, property_id=prop.id, code="FO", name="Front Office", department_type="front_office")
            session.add(dept)
            await session.flush()
            employee = Employee(
                tenant_id=t1,
                property_id=prop.id,
                department_id=dept.id,
                employee_number="E-1",
                first_name="Ada",
                last_name="Staff",
                display_name="Ada Staff",
                hire_date=date(2026, 1, 1),
                created_by=u1,
            )
            position = Position(tenant_id=t1, code="FD", name="Front Desk", created_by=u1)
            session.add_all([employee, position])
            await session.flush()
            session.add(
                EmploymentContract(
                    tenant_id=t1,
                    employee_id=employee.id,
                    contract_number="C-1",
                    position_id=position.id,
                    contract_type="full_time",
                    start_date=date(2026, 1, 1),
                    base_salary_amount=Decimal("3000.0000"),
                    pay_frequency="monthly",
                    status="active",
                    created_by=u1,
                )
            )
            session.add(
                EmployeeAssignment(
                    tenant_id=t1,
                    employee_id=employee.id,
                    property_id=prop.id,
                    department_id=dept.id,
                    assignment_type="primary",
                    effective_from=date(2026, 1, 1),
                    created_by=u1,
                )
            )
            shift = Shift(
                tenant_id=t1,
                property_id=prop.id,
                department_id=dept.id,
                code="AM",
                name="Morning",
                start_time=time(7, 0),
                end_time=time(15, 0),
                created_by=u1,
            )
            session.add(shift)
            await session.flush()
            session.add(
                ShiftAssignment(tenant_id=t1, property_id=prop.id, employee_id=employee.id, shift_id=shift.id, effective_from=date(2026, 12, 1), created_by=u1)
            )
            session.add(
                AttendanceRecord(
                    tenant_id=t1,
                    property_id=prop.id,
                    employee_id=employee.id,
                    shift_id=shift.id,
                    work_date=date(2026, 12, 17),
                    clock_in_at=datetime.now(timezone.utc),
                    created_by=u1,
                )
            )
            employee_id, position_id, shift_id = employee.id, position.id, shift.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    EmploymentContract(
                        tenant_id=t1,
                        employee_id=employee_id,
                        contract_number="C-2",
                        position_id=position_id,
                        contract_type="part_time",
                        start_date=date(2026, 6, 1),
                        base_salary_amount=Decimal("1000.0000"),
                        pay_frequency="monthly",
                        status="active",
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    EmployeeAssignment(
                        tenant_id=t1,
                        employee_id=employee_id,
                        property_id=prop.id,
                        assignment_type="primary",
                        effective_from=date(2026, 6, 1),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    AttendanceRecord(
                        tenant_id=t1,
                        property_id=prop.id,
                        employee_id=employee_id,
                        shift_id=shift_id,
                        work_date=date(2026, 12, 17),
                        clock_in_at=datetime.now(timezone.utc),
                        created_by=u1,
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            attendance = (await session.execute(text("SELECT count(*) FROM hr.attendance_record"))).scalar_one()
            assert attendance == 1

        async with tenant_session(t2) as session:
            employees = (await session.execute(text("SELECT count(*) FROM hr.employee"))).scalar_one()
            assert employees == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (AttendanceRecord, ShiftAssignment, Shift, EmployeeAssignment, EmploymentContract, Position, Employee):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Department).where(Department.tenant_id == tenant_id))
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


def test_hr_foundation() -> None:
    asyncio.run(_run())
