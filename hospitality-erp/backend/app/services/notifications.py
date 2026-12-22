"""Webhook and notification delivery services (DB-15).

Secrets are never stored in the database: endpoints carry a `secret_ref` that is
resolved at send time through an injected provider.
"""
import hashlib
import hmac
import json
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integrations import OutboxEvent, WebhookDelivery, WebhookEndpoint
from app.models.notifications import Notification, NotificationDelivery, NotificationTemplate
from app.resilience import CircuitOpen, call_with_timeout
from app.security.urls import validate_outbound_url
from app.settings import get_settings

Sender = Callable[[str, bytes, str], Awaitable[None]]
SecretProvider = Callable[[str], str]
NotificationSender = Callable[[str, str, str, str], Awaitable[None]]


def sign_payload(secret: str, body: bytes) -> str:
    """HMAC-SHA256 hex signature for a webhook body."""
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def enqueue_webhook_deliveries(session: AsyncSession, *, event: OutboxEvent) -> list[WebhookDelivery]:
    """Create one pending delivery per active endpoint, idempotently."""
    endpoints = (
        await session.execute(
            select(WebhookEndpoint).where(
                WebhookEndpoint.tenant_id == event.tenant_id, WebhookEndpoint.is_active.is_(True)
            )
        )
    ).scalars().all()
    created = []
    existing_endpoint_ids = set(
        (
            await session.execute(
                select(WebhookDelivery.endpoint_id).where(
                    WebhookDelivery.tenant_id == event.tenant_id,
                    WebhookDelivery.event_id == event.event_id,
                )
            )
        ).scalars().all()
    )
    for endpoint in endpoints:
        if endpoint.id in existing_endpoint_ids:
            continue
        delivery = WebhookDelivery(tenant_id=event.tenant_id, event_id=event.event_id, endpoint_id=endpoint.id)
        session.add(delivery)
        created.append(delivery)
    await session.flush()
    return created


async def deliver_webhook(
    session: AsyncSession,
    *,
    delivery_id: uuid.UUID,
    sender: Sender,
    secret_provider: SecretProvider,
) -> WebhookDelivery:
    delivery = await session.get(WebhookDelivery, delivery_id)
    if delivery is None:
        raise LookupError("Webhook delivery not found")
    endpoint = await session.get(WebhookEndpoint, delivery.endpoint_id)
    event = await session.get(OutboxEvent, delivery.event_id)
    if endpoint is None or event is None:
        raise LookupError("Webhook delivery has no endpoint or event")

    body = json.dumps(
        {"event_id": str(event.event_id), "event_type": event.event_type, "payload": event.payload},
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    signature = sign_payload(secret_provider(endpoint.secret_ref), body)
    delivery.attempts += 1
    delivery.last_attempt_at = datetime.now(timezone.utc)
    try:
        await call_with_timeout(
            lambda: sender(endpoint.endpoint_url, body, signature),
            timeout_seconds=get_settings().outbound_timeout_seconds,
            breaker_key=f"webhook:{endpoint.endpoint_url}",
        )
    except CircuitOpen:
        delivery.status = "failed"
        delivery.response_body = "circuit open"
    except TimeoutError:
        delivery.status = "failed"
        delivery.response_body = "timeout"
    except Exception:  # noqa: BLE001 - recorded as a failed attempt for retry
        delivery.status = "failed"
    else:
        delivery.status = "succeeded"
    await session.flush()
    return delivery


async def retry_failed_deliveries(
    session: AsyncSession, *, sender: Sender, secret_provider: SecretProvider, max_attempts: int = 5
) -> dict[str, int]:
    pending = (
        await session.execute(
            select(WebhookDelivery.id).where(
                WebhookDelivery.status == "failed", WebhookDelivery.attempts < max_attempts
            )
        )
    ).scalars().all()
    counts = {"retried": 0, "succeeded": 0, "failed": 0}
    for delivery_id in pending:
        delivery = await deliver_webhook(
            session, delivery_id=delivery_id, sender=sender, secret_provider=secret_provider
        )
        counts["retried"] += 1
        counts[delivery.status] += 1
    return counts


def render_notification(template: NotificationTemplate, payload: dict) -> tuple[str, str]:
    """Render subject/body with a safe mapping (unknown keys become empty)."""
    values = defaultdict(str, {key: str(value) for key, value in payload.items()})
    return template.subject_template.format_map(values), template.body_template.format_map(values)


async def create_notification(
    session: AsyncSession,
    *,
    template: NotificationTemplate,
    recipient_code: str,
    payload: dict,
    created_by: uuid.UUID,
    event_id: uuid.UUID | None = None,
) -> Notification:
    notification = Notification(
        tenant_id=template.tenant_id,
        template_id=template.id,
        event_id=event_id,
        recipient_code=recipient_code,
        payload=payload,
        created_by=created_by,
    )
    session.add(notification)
    await session.flush()
    return notification


async def queue_delivery(session: AsyncSession, *, notification: Notification) -> NotificationDelivery:
    template = await session.get(NotificationTemplate, notification.template_id)
    if template is None:
        raise LookupError("Notification template not found")
    delivery = NotificationDelivery(
        tenant_id=notification.tenant_id, notification_id=notification.id, channel=template.channel
    )
    session.add(delivery)
    await session.flush()
    return delivery


async def deliver_notification(
    session: AsyncSession, *, delivery_id: uuid.UUID, sender: NotificationSender
) -> NotificationDelivery:
    delivery = await session.get(NotificationDelivery, delivery_id)
    if delivery is None:
        raise LookupError("Notification delivery not found")
    notification = await session.get(Notification, delivery.notification_id)
    template = await session.get(NotificationTemplate, notification.template_id)
    subject, body = render_notification(template, notification.payload)
    delivery.attempts += 1
    try:
        await call_with_timeout(
            lambda: sender(subject, body, delivery.channel, notification.recipient_code),
            timeout_seconds=get_settings().outbound_timeout_seconds,
            breaker_key=f"notification:{delivery.channel}",
        )
    except CircuitOpen:
        delivery.status = "failed"
        delivery.error_reason = "circuit open"
    except TimeoutError:
        delivery.status = "failed"
        delivery.error_reason = "timeout"
    except Exception:  # noqa: BLE001 - recorded for retry
        delivery.status = "failed"
        delivery.error_reason = "sender failed"
    else:
        delivery.status = "sent"
        delivery.delivered_at = datetime.now(timezone.utc)
    await session.flush()
    return delivery


async def create_template(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    code: str,
    name: str,
    channel: str,
    subject_template: str,
    body_template: str,
    created_by: uuid.UUID,
) -> NotificationTemplate:
    if channel not in ("email", "sms"):
        raise ValueError("Channel must be email or sms")
    row = NotificationTemplate(
        tenant_id=tenant_id,
        code=code,
        name=name,
        channel=channel,
        subject_template=subject_template,
        body_template=body_template,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_templates(session: AsyncSession) -> list[NotificationTemplate]:
    return list((await session.execute(select(NotificationTemplate).order_by(NotificationTemplate.code))).scalars().all())


async def list_notifications(session: AsyncSession, *, limit: int = 50) -> list[Notification]:
    """Most recent notifications for the current tenant, newest first."""
    return list(
        (await session.execute(select(Notification).order_by(Notification.created_at.desc()).limit(limit)))
        .scalars()
        .all()
    )


async def create_webhook_endpoint(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    integration_connection_id: uuid.UUID,
    endpoint_url: str,
    secret_ref: str,
    created_by: uuid.UUID,
    is_active: bool = True,
) -> WebhookEndpoint:
    endpoint_url = validate_outbound_url(
        endpoint_url, allow_http=get_settings().environment == "local"
    )
    row = WebhookEndpoint(
        tenant_id=tenant_id,
        integration_connection_id=integration_connection_id,
        endpoint_url=endpoint_url,
        secret_ref=secret_ref,
        is_active=is_active,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_webhook_endpoints(session: AsyncSession) -> list[WebhookEndpoint]:
    return list((await session.execute(select(WebhookEndpoint).order_by(WebhookEndpoint.endpoint_url))).scalars().all())
