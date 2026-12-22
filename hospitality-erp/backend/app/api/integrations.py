"""Outbox inspection and retry endpoints."""
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.integrations import IntegrationConnection, IntegrationLog, WebhookDelivery
from app.models.notifications import Notification, NotificationTemplate
from app.schemas.integrations import (
    IntegrationConnectionCreate,
    NotificationCreate,
    NotificationTemplateCreate,
    WebhookEndpointCreate,
)
from app.services import integrations as service
from app.services import notifications as notification_service

router = APIRouter(prefix="/api/v1", tags=["integrations"])


@router.get("/outbox-events")
async def list_outbox_events(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    status_value: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    rows = await service.list_outbox(session, status_value=status_value, limit=limit, offset=offset)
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
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    rows = await service.list_dead_letters(session, limit=limit, offset=offset)
    return [
        {
            "id": str(row.id),
            "event_id": str(row.event_id),
            "reason": row.reason,
            "dead_lettered_at": row.dead_lettered_at.isoformat(),
        }
        for row in rows
    ]


@router.get("/outbox-events/summary")
async def outbox_summary(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    return await service.outbox_summary(session)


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


@router.post("/outbox-events/{event_id}/retry/undo")
async def undo_outbox_retry(
    event_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.retry"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        event = await service.undo_retry(session, event_id=event_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outbox event not found")
    except service.IntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"event_id": str(event.event_id), "status": event.status}


@router.post("/dead-letters/{dead_letter_id}/retry")
async def retry_dead_letter(
    dead_letter_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.retry"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        event = await service.retry_dead_letter(session, dead_letter_id=dead_letter_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dead letter not found")
    except service.IntegrationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"event_id": str(event.event_id), "status": event.status}


@router.get("/notification-templates")
async def list_notification_templates(
    principal: Annotated[TenantPrincipal, Depends(require_permission("notifications.template.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await notification_service.list_templates(session)
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "channel": r.channel, "is_active": r.is_active} for r in rows
    ]


@router.post("/notification-templates", status_code=status.HTTP_201_CREATED)
async def create_notification_template(
    payload: NotificationTemplateCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("notifications.template.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await notification_service.create_template(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate template code")
    return {"id": str(row.id), "code": row.code}


@router.get("/webhook-endpoints")
async def list_webhook_endpoints(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.webhook.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await notification_service.list_webhook_endpoints(session)
    return [
        {"id": str(r.id), "endpoint_url": r.endpoint_url, "is_active": r.is_active} for r in rows
    ]


@router.post("/webhook-endpoints", status_code=status.HTTP_201_CREATED)
async def create_webhook_endpoint(
    payload: WebhookEndpointCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.webhook.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await notification_service.create_webhook_endpoint(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate endpoint URL or invalid connection")
    return {"id": str(row.id), "endpoint_url": row.endpoint_url}


async def _console_sender(subject: str, body: str, channel: str, recipient: str) -> None:
    """Development sender: no external provider is configured."""
    print(f"[notification:{channel}] to={recipient} subject={subject!r} body={body!r}")


@router.get("/notifications")
async def list_notifications(
    principal: Annotated[TenantPrincipal, Depends(require_permission("notifications.send"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    limit: int = 50,
) -> list[dict]:
    rows = await notification_service.list_notifications(session, limit=min(max(limit, 1), 200))
    return [
        {
            "id": str(row.id),
            "template_id": str(row.template_id),
            "recipient_code": row.recipient_code,
            "status": row.status,
            "created_at": row.created_at.isoformat(),
            "read_at": row.read_at.isoformat() if row.read_at else None,
        }
        for row in rows
    ]


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("notifications.send"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    notification = await session.get(Notification, notification_id)
    if notification is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notification.read_at = datetime.now(timezone.utc)
    await session.flush()
    return {"id": str(notification.id), "read_at": notification.read_at.isoformat()}


@router.post("/notifications", status_code=status.HTTP_201_CREATED)
async def create_notification(
    payload: NotificationCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("notifications.send"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    template = await session.get(NotificationTemplate, payload.template_id)
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    if not template.is_active:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Template is inactive")
    notification = await notification_service.create_notification(
        session,
        template=template,
        recipient_code=payload.recipient_code,
        payload=payload.payload,
        created_by=principal.user_id,
        event_id=payload.event_id,
    )
    delivery = await notification_service.queue_delivery(session, notification=notification)
    return {"notification_id": str(notification.id), "delivery_id": str(delivery.id), "channel": delivery.channel}


@router.post("/notifications/{notification_id}/deliver")
async def deliver_notification(
    notification_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("notifications.send"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    from app.models.notifications import NotificationDelivery

    delivery = (
        await session.execute(
            select(NotificationDelivery)
            .where(NotificationDelivery.notification_id == notification_id)
            .order_by(NotificationDelivery.created_at)
        )
    ).scalars().first()
    if delivery is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery not found")
    result = await notification_service.deliver_notification(session, delivery_id=delivery.id, sender=_console_sender)
    return {"id": str(result.id), "status": result.status, "attempts": result.attempts}


@router.get("/integration-connections")
async def list_integration_connections(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.connection.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(IntegrationConnection).order_by(IntegrationConnection.name))).scalars().all()
    return [{"id": str(r.id), "provider": r.provider, "name": r.name, "is_active": r.is_active} for r in rows]


@router.post("/integration-connections", status_code=status.HTTP_201_CREATED)
async def create_integration_connection(
    payload: IntegrationConnectionCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.connection.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = IntegrationConnection(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate provider/name")
    return {"id": str(row.id), "name": row.name}


@router.get("/integration-logs")
async def list_integration_logs(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.log.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(IntegrationLog).order_by(IntegrationLog.occurred_at.desc()).limit(100))).scalars().all()
    return [
        {"id": str(r.id), "action": r.action, "status": r.status, "occurred_at": r.occurred_at.isoformat()} for r in rows
    ]


@router.get("/webhook-deliveries")
async def list_webhook_deliveries(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.webhook.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(WebhookDelivery).order_by(WebhookDelivery.created_at.desc()).limit(100))).scalars().all()
    return [
        {"id": str(r.id), "event_id": str(r.event_id), "endpoint_id": str(r.endpoint_id), "status": r.status, "attempts": r.attempts}
        for r in rows
    ]
