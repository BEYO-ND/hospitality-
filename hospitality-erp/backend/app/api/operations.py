"""Housekeeping task and inspection endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.operations import HousekeepingTask, HousekeepingTaskType, MaintenanceRequest, RoomStatus, WorkOrder
from app.schemas.operations import (
    InspectionCreate,
    MaintenanceRequestCreate,
    TaskAssign,
    TaskComplete,
    TaskCreate,
    WorkOrderCreate,
    WorkOrderLineCreate,
)
from app.services import operations as service

router = APIRouter(prefix="/api/v1", tags=["operations"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if isinstance(exc, IntegrityError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate or invalid reference")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


@router.get("/housekeeping/task-types")
async def list_housekeeping_task_types(
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.housekeeping.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(HousekeepingTaskType).order_by(HousekeepingTaskType.name))).scalars().all()
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "status": r.status}
        for r in rows
        if r.status == "active"
    ]


@router.get("/room-status/{accommodation_unit_id}")
async def get_room_status(
    accommodation_unit_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.room_status.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = (
        await session.execute(select(RoomStatus).where(RoomStatus.accommodation_unit_id == accommodation_unit_id))
    ).scalars().first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Room status not found")
    return {"accommodation_unit_id": str(row.accommodation_unit_id), "status_code": row.status_code}


@router.get("/housekeeping-tasks")
async def list_tasks(
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.housekeeping.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(HousekeepingTask).order_by(HousekeepingTask.created_at.desc()).limit(100))
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "task_number": row.task_number,
            "status": row.status,
            "accommodation_unit_id": str(row.accommodation_unit_id),
            "assigned_to_employee_id": str(row.assigned_to_employee_id) if row.assigned_to_employee_id else None,
        }
        for row in rows
    ]


@router.post("/housekeeping-tasks", status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.housekeeping.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        task = await service.create_task(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError as exc:
        raise _error(exc)
    return {"id": str(task.id), "task_number": task.task_number, "status": task.status}


@router.post("/housekeeping-tasks/{task_id}/assign")
async def assign_task(
    task_id: uuid.UUID,
    payload: TaskAssign,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.housekeeping.assign"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        task = await service.assign_task(session, task_id=task_id, employee_id=payload.employee_id)
    except (LookupError, service.RoomStatusError) as exc:
        raise _error(exc)
    return {"id": str(task.id), "status": task.status, "assigned_to": str(task.assigned_to_employee_id)}


@router.post("/housekeeping-tasks/{task_id}/complete")
async def complete_task(
    task_id: uuid.UUID,
    payload: TaskComplete,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.housekeeping.complete"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        task = await service.complete_task(
            session, task_id=task_id, changed_by=principal.user_id, inspection_required=payload.inspection_required
        )
    except (LookupError, service.RoomStatusError) as exc:
        raise _error(exc)
    return {"id": str(task.id), "status": task.status, "completed_at": task.completed_at.isoformat() if task.completed_at else None}


@router.post("/room-inspections", status_code=status.HTTP_201_CREATED)
async def record_inspection(
    payload: InspectionCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.inspection.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        inspection = await service.record_inspection(
            session,
            task_id=payload.task_id,
            inspector_employee_id=payload.inspector_employee_id,
            result=payload.result,
            items=[item.model_dump() for item in payload.items],
            created_by=principal.user_id,
        )
    except (LookupError, service.RoomStatusError) as exc:
        raise _error(exc)
    return {"id": str(inspection.id), "inspection_number": inspection.inspection_number, "result": inspection.result}


@router.get("/maintenance-requests")
async def list_maintenance_requests(
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.maintenance.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(MaintenanceRequest).order_by(MaintenanceRequest.requested_at.desc()).limit(100))
    ).scalars().all()
    return [
        {"id": str(r.id), "request_number": r.request_number, "title": r.title, "status": r.status, "priority": r.priority}
        for r in rows
    ]


@router.post("/maintenance-requests", status_code=status.HTTP_201_CREATED)
async def create_maintenance_request(
    payload: MaintenanceRequestCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.maintenance.request"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_maintenance_request(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid reference")
    return {"id": str(row.id), "request_number": row.request_number, "status": row.status}


@router.get("/work-orders")
async def list_work_orders(
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.work_order.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(WorkOrder).order_by(WorkOrder.created_at.desc()).limit(100))).scalars().all()
    return [
        {"id": str(r.id), "work_order_number": r.work_order_number, "status": r.status, "total_cost": str(r.total_cost)}
        for r in rows
    ]


@router.post("/work-orders", status_code=status.HTTP_201_CREATED)
async def create_work_order(
    payload: WorkOrderCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.work_order.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_work_order(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid reference")
    return {"id": str(row.id), "work_order_number": row.work_order_number, "status": row.status}


@router.post("/work-orders/{work_order_id}/lines", status_code=status.HTTP_201_CREATED)
async def add_work_order_line(
    work_order_id: uuid.UUID,
    payload: WorkOrderLineCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.work_order.update"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.add_work_order_line(session, work_order_id=work_order_id, **payload.model_dump())
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found")
    except service.RoomStatusError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid reference")
    return {"id": str(row.id), "line_no": row.line_no, "line_cost": str(row.line_cost)}


@router.post("/work-orders/{work_order_id}/complete")
async def complete_work_order(
    work_order_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("operations.work_order.complete"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.complete_work_order(session, work_order_id=work_order_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found")
    except service.RoomStatusError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "status": row.status, "total_cost": str(row.total_cost)}
