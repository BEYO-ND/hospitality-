"""Outbox inspection and retry endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.services import integrations as service

router = APIRouter(prefix="/api/v1", tags=["integrations"])


@router.get("/outbox-events")
async def list_outbox_events(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    status_value: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    rows = await service.list_outbox(session, status_value=status_value, limit=limit)
    return [
        {
            "event_id": str(row.event_id),
            "event_type": row.event_type,
            "status": row.status,
            "attempts": row.attempts,
            "occurred_at": row.occurred_at.isoformat(),
            "dead_letter_reason": row.dead_letter_reason,
        }
        for row in rows
    ]


@router.get("/dead-letters")
async def list_dead_letters(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    rows = await service.list_dead_letters(session, limit=limit)
    return [
        {
            "id": str(row.id),
            "event_id": str(row.event_id),
            "reason": row.reason,
            "dead_lettered_at": row.dead_lettered_at.isoformat(),
        }
        for row in rows
    ]


@router.post("/outbox-events/{event_id}/retry")
async def retry_outbox_event(
    event_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.retry"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        event = await service.retry_event(session, event_id=event_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outbox event not found")
    except service.IntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"event_id": str(event.event_id), "status": event.status}
