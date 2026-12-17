"""Housekeeping and room-status services (DB-13)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.operations import (
    HousekeepingTask,
    RoomInspection,
    RoomInspectionItem,
    RoomStatus,
    RoomStatusLog,
)
from app.services.outbox import emit_event


class RoomStatusError(Exception):
    """Base class for room-status failures."""


async def update_room_status(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    accommodation_unit_id: uuid.UUID,
    to_code: str,
    changed_by: uuid.UUID,
    source: str = "housekeeping",
    reason: str | None = None,
) -> RoomStatus:
    current = (
        await session.execute(
            select(RoomStatus).where(
                RoomStatus.tenant_id == tenant_id,
                RoomStatus.property_id == property_id,
                RoomStatus.accommodation_unit_id == accommodation_unit_id,
            )
        )
    ).scalars().first()
    if current is None:
        raise RoomStatusError("Room status row does not exist for this unit")
    if current.status_code == to_code:
        raise RoomStatusError("Room is already in the requested status")

    now = datetime.now(timezone.utc)
    session.add(
        RoomStatusLog(
            tenant_id=tenant_id,
            property_id=property_id,
            accommodation_unit_id=accommodation_unit_id,
            room_status_id=current.id,
            from_code=current.status_code,
            to_code=to_code,
            reason=reason,
            occurred_at=now,
            changed_by=changed_by,
            correlation_id=uuid.uuid4(),
        )
    )
    current.status_code = to_code
    current.status_changed_at = now
    current.source = source
    await session.flush()
    await emit_event(
        session,
        tenant_id=tenant_id,
        event_type="room.status.changed",
        aggregate_type="room_status",
        aggregate_id=current.id,
        property_id=property_id,
        payload={"unit_id": str(accommodation_unit_id), "to_code": to_code},
    )
    return current


async def create_task(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    accommodation_unit_id: uuid.UUID,
    task_type_id: uuid.UUID,
    created_by: uuid.UUID,
    source: str = "manual",
    source_id: uuid.UUID | None = None,
    priority: str = "normal",
    due_at: datetime | None = None,
    assigned_to_employee_id: uuid.UUID | None = None,
) -> HousekeepingTask:
    task = HousekeepingTask(
        tenant_id=tenant_id,
        property_id=property_id,
        accommodation_unit_id=accommodation_unit_id,
        task_type_id=task_type_id,
        task_number=f"HK-{uuid.uuid4().hex[:8].upper()}",
        source=source,
        source_id=source_id,
        priority=priority,
        due_at=due_at,
        assigned_to_employee_id=assigned_to_employee_id,
        status="assigned" if assigned_to_employee_id else "pending",
        created_by=created_by,
    )
    session.add(task)
    await session.flush()
    return task


async def assign_task(
    session: AsyncSession, *, task_id: uuid.UUID, employee_id: uuid.UUID
) -> HousekeepingTask:
    task = await session.get(HousekeepingTask, task_id)
    if task is None:
        raise LookupError("Task not found")
    if task.status in ("completed", "cancelled"):
        raise RoomStatusError("Task is terminal")
    task.assigned_to_employee_id = employee_id
    task.status = "assigned"
    await session.flush()
    return task


async def complete_task(
    session: AsyncSession,
    *,
    task_id: uuid.UUID,
    changed_by: uuid.UUID,
    inspection_required: bool = False,
) -> HousekeepingTask:
    task = await session.get(HousekeepingTask, task_id)
    if task is None:
        raise LookupError("Task not found")
    if task.status == "completed":
        raise RoomStatusError("Task already completed")
    task.status = "completed"
    task.completed_at = datetime.now(timezone.utc)
    await session.flush()
    if not inspection_required:
        current = (
            await session.execute(select(RoomStatus.status_code).where(RoomStatus.accommodation_unit_id == task.accommodation_unit_id))
        ).scalar_one_or_none()
        if current != "clean":
            await update_room_status(
                session,
                tenant_id=task.tenant_id,
                property_id=task.property_id,
                accommodation_unit_id=task.accommodation_unit_id,
                to_code="clean",
                changed_by=changed_by,
                reason="cleaning_completed",
            )
    return task


async def record_inspection(
    session: AsyncSession,
    *,
    task_id: uuid.UUID,
    inspector_employee_id: uuid.UUID | None,
    result: str,
    items: list[dict],
    created_by: uuid.UUID,
) -> RoomInspection:
    task = await session.get(HousekeepingTask, task_id)
    if task is None:
        raise LookupError("Task not found")
    if result not in ("pass", "fail", "conditional"):
        raise RoomStatusError("Invalid inspection result")

    inspection = RoomInspection(
        tenant_id=task.tenant_id,
        property_id=task.property_id,
        accommodation_unit_id=task.accommodation_unit_id,
        housekeeping_task_id=task.id,
        inspection_number=f"INS-{uuid.uuid4().hex[:8].upper()}",
        inspector_employee_id=inspector_employee_id,
        inspected_at=datetime.now(timezone.utc),
        result=result,
        status="completed",
        created_by=created_by,
    )
    session.add(inspection)
    await session.flush()
    for index, item in enumerate(items, start=1):
        session.add(
            RoomInspectionItem(
                tenant_id=task.tenant_id,
                room_inspection_id=inspection.id,
                line_no=index,
                item_name=item["item_name"],
                result=item["result"],
                notes=item.get("notes"),
            )
        )
    await session.flush()

    if result == "pass":
        current = (
            await session.execute(select(RoomStatus.status_code).where(RoomStatus.accommodation_unit_id == task.accommodation_unit_id))
        ).scalar_one_or_none()
        if current != "inspected":
            await update_room_status(
                session,
                tenant_id=task.tenant_id,
                property_id=task.property_id,
                accommodation_unit_id=task.accommodation_unit_id,
                to_code="inspected",
                changed_by=created_by,
                reason="inspection_passed",
            )
    else:
        current = (
            await session.execute(select(RoomStatus.status_code).where(RoomStatus.accommodation_unit_id == task.accommodation_unit_id))
        ).scalar_one_or_none()
        if current != "dirty":
            await update_room_status(
                session,
                tenant_id=task.tenant_id,
                property_id=task.property_id,
                accommodation_unit_id=task.accommodation_unit_id,
                to_code="dirty",
                changed_by=created_by,
                reason="inspection_failed",
            )
        await create_task(
            session,
            tenant_id=task.tenant_id,
            property_id=task.property_id,
            accommodation_unit_id=task.accommodation_unit_id,
            task_type_id=task.task_type_id,
            created_by=created_by,
            source="inspection_followup",
            source_id=inspection.id,
            priority="high",
        )
    return inspection
