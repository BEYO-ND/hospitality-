"""Tests for webhook and notification delivery.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.integrations import IntegrationConnection, OutboxEvent, WebhookDelivery, WebhookEndpoint
from app.models.notifications import Notification, NotificationDelivery, NotificationTemplate
from app.models.tenancy import Tenant
from app.services.notifications import (
    create_notification,
    deliver_notification,
    deliver_webhook,
    enqueue_webhook_deliveries,
    queue_delivery,
    render_notification,
    retry_failed_deliveries,
    sign_payload,
)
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
        session.add(Tenant(id=tenant_id, code=f"hook-{suffix}", name="Hook", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"hook-{suffix}@example.com", display_name="Hook User"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            connection = IntegrationConnection(tenant_id=tenant_id, provider="webhook", name="Main", created_by=user_id)
            session.add(connection)
            await session.flush()
            endpoint = WebhookEndpoint(
                tenant_id=tenant_id,
                integration_connection_id=connection.id,
                endpoint_url="https://example.com/hook",
                secret_ref="secrets/hook/main",
                created_by=user_id,
            )
            event = OutboxEvent(
                tenant_id=tenant_id,
                event_type="reservation.confirmed",
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="reservation",
                aggregate_id=uuid.uuid4(),
                payload={"reservation_id": "abc"},
            )
            template = NotificationTemplate(
                tenant_id=tenant_id,
                code="WELCOME",
                name="Welcome",
                channel="email",
                subject_template="Hello {name}",
                body_template="Welcome {name}, booking {code}.",
                created_by=user_id,
            )
            session.add_all([endpoint, event, template])
            await session.flush()
            event_id, template_id = event.event_id, template.id

        sent = []

        async def ok_sender(url: str, body: bytes, signature: str) -> None:
            sent.append((url, body, signature))

        async def failing_sender(url: str, body: bytes, signature: str) -> None:
            raise RuntimeError("endpoint down")

        secrets = {"secrets/hook/main": "top-secret"}

        async with tenant_session(tenant_id) as session:
            event = await session.get(OutboxEvent, event_id)
            created = await enqueue_webhook_deliveries(session, event=event)
            assert len(created) == 1
            delivery_id = created[0].id
            again = await enqueue_webhook_deliveries(session, event=event)
            assert again == []

        assert sign_payload("top-secret", b"body") == sign_payload("top-secret", b"body")
        assert sign_payload("top-secret", b"body") != sign_payload("other", b"body")

        async with tenant_session(tenant_id) as session:
            failed = await deliver_webhook(session, delivery_id=delivery_id, sender=failing_sender, secret_provider=secrets.get)
            assert failed.status == "failed"
            assert failed.attempts == 1

        async with tenant_session(tenant_id) as session:
            counts = await retry_failed_deliveries(session, sender=ok_sender, secret_provider=secrets.get)
            assert counts == {"retried": 1, "succeeded": 1, "failed": 0}
        assert sent and sent[0][0] == "https://example.com/hook"

        async with tenant_session(tenant_id) as session:
            template = await session.get(NotificationTemplate, template_id)
            notification = await create_notification(
                session, template=template, recipient_code="guest@example.com", payload={"name": "Ada", "code": "R1"}, created_by=user_id
            )
            delivery = await queue_delivery(session, notification=notification)
            notification_delivery_id = delivery.id
            subject, body = render_notification(template, {"name": "Ada", "code": "R1"})
            assert subject == "Hello Ada"
            assert body == "Welcome Ada, booking R1."

        async def notification_sender(subject: str, body: str, channel: str, recipient: str) -> None:
            sent.append((subject, channel, recipient))

        async with tenant_session(tenant_id) as session:
            delivered = await deliver_notification(session, delivery_id=notification_delivery_id, sender=notification_sender)
            assert delivered.status == "sent"
            assert delivered.delivered_at is not None
        assert sent[-1] == ("Hello Ada", "email", "guest@example.com")

        async with tenant_session(tenant_id) as session:
            stored = (await session.execute(text("SELECT secret_ref FROM integrations.webhook_endpoint"))).scalar_one()
            assert stored == "secrets/hook/main"
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (NotificationDelivery, Notification, NotificationTemplate, WebhookDelivery, WebhookEndpoint, IntegrationConnection, OutboxEvent):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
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


def test_webhook_and_notification_delivery() -> None:
    asyncio.run(_run())
