"""Housekeeping task and inspection endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.operations import HousekeepingTask, RoomStatus
from app.schemas.operations import InspectionCreate, TaskAssign, TaskComplete, TaskCreate
from app.services import operations as service

router = APIRouter(prefix="/api/v1", tags=["operations"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if isinstance(exc, IntegrityError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate or invalid reference")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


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
