"""API tests for housekeeping tasks, inspections and room status.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.integrations import OutboxEvent
from app.models.operations import (
    HousekeepingTask,
    HousekeepingTaskType,
    MaintenanceRequest,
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
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "operations.room_status.read",
    "operations.housekeeping.create",
    "operations.housekeeping.assign",
    "operations.housekeeping.complete",
    "operations.inspection.create",
    "operations.housekeeping.read",
    "operations.maintenance.read",
    "operations.maintenance.request",
    "operations.work_order.read",
    "operations.work_order.create",
    "operations.work_order.update",
    "operations.work_order.complete",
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
        session.add(Tenant(id=tenant_id, code=f"opsapi-{suffix}", name="Ops API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"opsapi-{suffix}@example.com", display_name="Ops API User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for("operations"))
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
            prop = Property(tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=user_id)
            session.add(prop)
            await session.flush()
            category = AccommodationCategory(tenant_id=tenant_id, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=user_id)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=tenant_id, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=user_id)
            session.add(unit)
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
            role = Role(tenant_id=tenant_id, code="hk", name="Housekeeping", created_by=user_id)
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
            property_id, unit_id, task_type_id = prop.id, unit.id, task_type.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            status_before = await client.get(f"/api/v1/room-status/{unit_id}", headers=headers)
            assert status_before.status_code == 200
            assert status_before.json()["status_code"] == "dirty"

            types = await client.get("/api/v1/housekeeping/task-types", headers=headers)
            assert types.status_code == 200
            assert [row["name"] for row in types.json()] == ["Cleaning"]

            task = await client.post(
                "/api/v1/housekeeping-tasks",
                json={"property_id": str(property_id), "accommodation_unit_id": str(unit_id), "task_type_id": str(task_type_id)},
                headers=headers,
            )
            assert task.status_code == 201
            task_id = task.json()["id"]
            tasks = await client.get("/api/v1/housekeeping-tasks", headers=headers)
            assert tasks.status_code == 200
            assert len(tasks.json()) == 1

            completed = await client.post(
                f"/api/v1/housekeeping-tasks/{task_id}/complete",
                json={"inspection_required": False},
                headers=headers,
            )
            assert completed.status_code == 200
            status_after = await client.get(f"/api/v1/room-status/{unit_id}", headers=headers)
            assert status_after.json()["status_code"] == "clean"

            again = await client.post(
                f"/api/v1/housekeeping-tasks/{task_id}/complete",
                json={"inspection_required": False},
                headers=headers,
            )
            assert again.status_code == 409

            task2 = await client.post(
                "/api/v1/housekeeping-tasks",
                json={"property_id": str(property_id), "accommodation_unit_id": str(unit_id), "task_type_id": str(task_type_id)},
                headers=headers,
            )
            task2_id = task2.json()["id"]
            await client.post(f"/api/v1/housekeeping-tasks/{task2_id}/complete", json={"inspection_required": True}, headers=headers)
            status_inspection = await client.get(f"/api/v1/room-status/{unit_id}", headers=headers)
            assert status_inspection.json()["status_code"] == "clean"

            inspection = await client.post(
                "/api/v1/room-inspections",
                json={"task_id": task2_id, "result": "fail", "items": [{"item_name": "Bathroom", "result": "fail"}]},
                headers=headers,
            )
            assert inspection.status_code == 201

            request_resp = await client.post(
                "/api/v1/maintenance-requests",
                json={"property_id": str(property_id), "title": "AC noise", "accommodation_unit_id": str(unit_id)},
                headers=headers,
            )
            assert request_resp.status_code == 201
            request_id = request_resp.json()["id"]
            order_resp = await client.post(
                "/api/v1/work-orders",
                json={"property_id": str(property_id), "maintenance_request_id": request_id},
                headers=headers,
            )
            assert order_resp.status_code == 201
            order_id = order_resp.json()["id"]
            line_resp = await client.post(
                f"/api/v1/work-orders/{order_id}/lines",
                json={"description": "Replace filter", "labor_hours": "2", "labor_rate": "25"},
                headers=headers,
            )
            assert line_resp.status_code == 201
            assert Decimal(line_resp.json()["line_cost"]) == Decimal("50")
            complete_resp = await client.post(f"/api/v1/work-orders/{order_id}/complete", headers=headers)
            assert complete_resp.status_code == 200
            assert Decimal(complete_resp.json()["total_cost"]) == Decimal("50")
            complete_again = await client.post(f"/api/v1/work-orders/{order_id}/complete", headers=headers)
            assert complete_again.status_code == 409
            orders = await client.get("/api/v1/work-orders", headers=headers)
            assert len(orders.json()) == 1
            status_failed = await client.get(f"/api/v1/room-status/{unit_id}", headers=headers)
            assert status_failed.json()["status_code"] == "dirty"

        async with tenant_session(tenant_id) as session:
            events = (await session.execute(text("SELECT event_type FROM integrations.outbox_event ORDER BY created_at"))).scalars().all()
            assert events == ["room.status.changed", "room.status.changed"]
            followups = (
                await session.execute(text("SELECT count(*) FROM operations.housekeeping_task WHERE source = 'inspection_followup'"))
            ).scalar_one()
            assert followups == 1
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (WorkOrderLine, WorkOrder, MaintenanceRequest, RoomInspectionItem, RoomInspection, HousekeepingTask, HousekeepingTaskType, RoomStatusLog, RoomStatus):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tenant_id))
            await session.execute(delete(AccommodationUnit).where(AccommodationUnit.tenant_id == tenant_id))
            await session.execute(delete(AccommodationCategory).where(AccommodationCategory.tenant_id == tenant_id))
            await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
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


def test_housekeeping_api() -> None:
    asyncio.run(_run())
