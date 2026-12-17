"""Integration test: housekeeping and maintenance foundation.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.operations import (
    AssetConditionLog,
    HousekeepingSchedule,
    HousekeepingTask,
    HousekeepingTaskType,
    MaintenanceAsset,
    MaintenanceAssetCategory,
    MaintenanceRequest,
    MaintenanceSchedule,
    MaintenanceScheduleRun,
    RoomInspection,
    RoomInspectionItem,
    RoomStatus,
    RoomStatusLog,
    WorkOrder,
    WorkOrderLine,
)
from app.models.organization import Organization, Property
from app.models.pms import AccommodationCategory, AccommodationUnit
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
        session.add(Tenant(id=t1, code=f"ops-one-{suffix}", name="Ops One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"ops-two-{suffix}", name="Ops Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"ops-{suffix}@example.com", display_name="Ops User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            category = AccommodationCategory(tenant_id=t1, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=u1)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=t1, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=u1)
            session.add(unit)
            await session.flush()
            status_row = RoomStatus(
                tenant_id=t1,
                property_id=prop.id,
                accommodation_unit_id=unit.id,
                status_code="dirty",
                status_changed_at=datetime.now(timezone.utc),
                created_by=u1,
            )
            session.add(status_row)
            await session.flush()
            session.add(
                RoomStatusLog(
                    tenant_id=t1,
                    property_id=prop.id,
                    accommodation_unit_id=unit.id,
                    room_status_id=status_row.id,
                    from_code="clean",
                    to_code="dirty",
                    occurred_at=datetime.now(timezone.utc),
                    changed_by=u1,
                )
            )
            task_type = HousekeepingTaskType(tenant_id=t1, code="CLEAN", name="Cleaning", created_by=u1)
            session.add(task_type)
            await session.flush()
            schedule = HousekeepingSchedule(
                tenant_id=t1,
                property_id=prop.id,
                accommodation_unit_id=unit.id,
                task_type_id=task_type.id,
                schedule_number="SCH-1",
                recurrence_rule="daily",
                effective_from=datetime.now(timezone.utc).date(),
                created_by=u1,
            )
            session.add(schedule)
            await session.flush()
            task = HousekeepingTask(
                tenant_id=t1,
                property_id=prop.id,
                accommodation_unit_id=unit.id,
                task_type_id=task_type.id,
                schedule_id=schedule.id,
                task_number="TSK-1",
                source="schedule",
                source_id=uuid.uuid4(),
                created_by=u1,
            )
            session.add(task)
            await session.flush()
            inspection = RoomInspection(
                tenant_id=t1,
                property_id=prop.id,
                accommodation_unit_id=unit.id,
                housekeeping_task_id=task.id,
                inspection_number="INS-1",
                result="pass",
                status="completed",
                inspected_at=datetime.now(timezone.utc),
                created_by=u1,
            )
            session.add(inspection)
            await session.flush()
            session.add(RoomInspectionItem(tenant_id=t1, room_inspection_id=inspection.id, line_no=1, item_name="Bathroom", result="pass"))
            asset_category = MaintenanceAssetCategory(tenant_id=t1, code="HVAC", name="HVAC", created_by=u1)
            session.add(asset_category)
            await session.flush()
            asset = MaintenanceAsset(
                tenant_id=t1,
                property_id=prop.id,
                asset_number="AST-1",
                category_id=asset_category.id,
                name="Air conditioner",
                condition_code="good",
                created_by=u1,
            )
            session.add(asset)
            await session.flush()
            session.add(
                AssetConditionLog(
                    tenant_id=t1,
                    property_id=prop.id,
                    asset_id=asset.id,
                    from_code="good",
                    to_code="fair",
                    occurred_at=datetime.now(timezone.utc),
                    changed_by=u1,
                )
            )
            request = MaintenanceRequest(
                tenant_id=t1,
                property_id=prop.id,
                asset_id=asset.id,
                request_number="MR-1",
                source_module="housekeeping",
                source_id=uuid.uuid4(),
                title="AC noise",
                requested_at=datetime.now(timezone.utc),
                created_by=u1,
            )
            session.add(request)
            await session.flush()
            order = WorkOrder(
                tenant_id=t1,
                property_id=prop.id,
                work_order_number="WO-1",
                maintenance_request_id=request.id,
                asset_id=asset.id,
                work_order_type="corrective",
                status="scheduled",
                created_by=u1,
            )
            session.add(order)
            await session.flush()
            session.add(
                WorkOrderLine(
                    tenant_id=t1,
                    property_id=prop.id,
                    work_order_id=order.id,
                    line_no=1,
                    description="Replace filter",
                    line_cost=Decimal("25.0000"),
                )
            )
            schedule = MaintenanceSchedule(
                tenant_id=t1,
                property_id=prop.id,
                asset_id=asset.id,
                schedule_number="MS-1",
                schedule_type="preventive",
                recurrence_rule="monthly",
                next_due_date=datetime.now(timezone.utc).date(),
                effective_from=datetime.now(timezone.utc).date(),
                created_by=u1,
            )
            session.add(schedule)
            await session.flush()
            session.add(
                MaintenanceScheduleRun(
                    tenant_id=t1,
                    property_id=prop.id,
                    maintenance_schedule_id=schedule.id,
                    due_date=datetime.now(timezone.utc).date(),
                    work_order_id=order.id,
                    status="generated",
                    generated_at=datetime.now(timezone.utc),
                    created_by=u1,
                )
            )
            unit_id, status_id, task_type_id, source_id, inspection_id = unit.id, status_row.id, task_type.id, task.source_id, inspection.id
            _asset_id, request_source, schedule_id, _order_id, run_due = asset.id, request.source_id, schedule.id, order.id, datetime.now(timezone.utc).date()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    RoomStatusLog(
                        tenant_id=t1,
                        property_id=prop.id,
                        accommodation_unit_id=unit_id,
                        room_status_id=status_id,
                        from_code="dirty",
                        to_code="dirty",
                        occurred_at=datetime.now(timezone.utc),
                        changed_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    HousekeepingTask(
                        tenant_id=t1,
                        property_id=prop.id,
                        accommodation_unit_id=unit_id,
                        task_type_id=task_type_id,
                        task_number="TSK-2",
                        source="schedule",
                        source_id=source_id,
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(RoomInspectionItem(tenant_id=t1, room_inspection_id=inspection_id, line_no=1, item_name="Duplicate", result="pass"))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    MaintenanceRequest(
                        tenant_id=t1,
                        property_id=prop.id,
                        request_number="MR-2",
                        source_module="housekeeping",
                        source_id=request_source,
                        title="Duplicate source",
                        requested_at=datetime.now(timezone.utc),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    MaintenanceScheduleRun(
                        tenant_id=t1,
                        property_id=prop.id,
                        maintenance_schedule_id=schedule_id,
                        due_date=run_due,
                        status="skipped",
                        created_by=u1,
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            tasks = (await session.execute(text("SELECT count(*) FROM operations.housekeeping_task"))).scalar_one()
            assert tasks == 1
            items = (await session.execute(text("SELECT count(*) FROM operations.room_inspection_item"))).scalar_one()
            assert items == 1

        async with tenant_session(t2) as session:
            statuses = (await session.execute(text("SELECT count(*) FROM operations.room_status"))).scalar_one()
            assert statuses == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (MaintenanceScheduleRun, MaintenanceSchedule, WorkOrderLine, WorkOrder, MaintenanceRequest, AssetConditionLog, MaintenanceAsset, MaintenanceAssetCategory):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                for model in (RoomInspectionItem, RoomInspection, HousekeepingTask, HousekeepingSchedule, HousekeepingTaskType, RoomStatusLog, RoomStatus):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(AccommodationUnit).where(AccommodationUnit.tenant_id == tenant_id))
                await session.execute(delete(AccommodationCategory).where(AccommodationCategory.tenant_id == tenant_id))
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


def test_operations_foundation() -> None:
    asyncio.run(_run())
