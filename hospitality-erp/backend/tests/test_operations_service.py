"""Branch coverage for the operations services.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.hr import Employee
from app.models.identity import User
from app.models.integrations import OutboxEvent
from app.models.operations import (
    HousekeepingTask,
    HousekeepingTaskType,
    RoomInspection,
    RoomInspectionItem,
    RoomStatus,
    RoomStatusLog,
)
from app.models.organization import Organization, Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.tenancy import Tenant
from app.services import operations as service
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
        session.add(Tenant(id=tenant_id, code=f"opssvc-{suffix}", name="Ops Service", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"opssvc-{suffix}@example.com", display_name="Ops Service User"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=user_id)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=user_id)
            session.add(prop)
            await session.flush()
            category = AccommodationCategory(tenant_id=tenant_id, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=user_id)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=tenant_id, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=user_id)
            employee = Employee(tenant_id=tenant_id, employee_number="E-1", first_name="Ada", last_name="Staff", display_name="Ada Staff", hire_date=datetime.now(timezone.utc).date(), created_by=user_id)
            session.add_all([unit, employee])
            await session.flush()
            session.add(
                RoomStatus(
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    accommodation_unit_id=unit.id,
                    status_code="dirty",
                    status_changed_at=datetime.now(timezone.utc),
                    created_by=user_id,
                )
            )
            task_type = HousekeepingTaskType(tenant_id=tenant_id, code="CLEAN", name="Cleaning", created_by=user_id)
            session.add(task_type)
            await session.flush()
            task = await service.create_task(
                session,
                tenant_id=tenant_id,
                property_id=prop.id,
                accommodation_unit_id=unit.id,
                task_type_id=task_type.id,
                created_by=user_id,
            )
            unit_id, employee_id, task_id = unit.id, employee.id, task.id

        async with tenant_session(tenant_id) as session:
            assigned = await service.assign_task(session, task_id=task_id, employee_id=employee_id)
            assert assigned.status == "assigned"
            completed = await service.complete_task(session, task_id=task_id, changed_by=user_id, inspection_required=True)
            assert completed.status == "completed"
            with pytest.raises(service.RoomStatusError):
                await service.assign_task(session, task_id=task_id, employee_id=employee_id)
            with pytest.raises(service.RoomStatusError):
                await service.update_room_status(
                    session,
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    accommodation_unit_id=unit_id,
                    to_code="dirty",
                    changed_by=user_id,
                )
            with pytest.raises(service.RoomStatusError):
                await service.record_inspection(
                    session, task_id=task_id, inspector_employee_id=None, result="bogus", items=[], created_by=user_id
                )
            inspection = await service.record_inspection(
                session,
                task_id=task_id,
                inspector_employee_id=employee_id,
                result="pass",
                items=[{"item_name": "Bathroom", "result": "pass"}],
                created_by=user_id,
            )
            assert inspection.result == "pass"

        async with tenant_session(tenant_id) as session:
            status_code = (await session.execute(text("SELECT status_code FROM operations.room_status"))).scalar_one()
            assert status_code == "inspected"
            logs = (await session.execute(text("SELECT count(*) FROM operations.room_status_log"))).scalar_one()
            assert logs == 1
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (RoomInspectionItem, RoomInspection, HousekeepingTask, HousekeepingTaskType, RoomStatusLog, RoomStatus):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tenant_id))
            for model in (AccommodationUnit, AccommodationCategory, Property, Employee):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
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


def test_operations_service_branches() -> None:
    asyncio.run(_run())
