"""Integration test: outbox, webhooks and SaaS usage link.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import httpx
import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.audit import PlatformAuditLog
from app.models.billing import BillingPeriod, UsageRecord
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.integrations import (
    IntegrationConnection,
    OutboxDeadLetter,
    OutboxEvent,
    WebhookDelivery,
    WebhookEndpoint,
)
from app.models.notifications import Notification, NotificationDelivery, NotificationTemplate
from app.models.platform import UsageMetric
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session
from app.worker import _monitor_outbox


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
        session.add(Tenant(id=t1, code=f"int-one-{suffix}", name="Int One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"int-two-{suffix}", name="Int Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"int-{suffix}@example.com", display_name="Int User"))
        metric_id = (
            await session.execute(text("SELECT id FROM platform.usage_metric WHERE event_type = 'reservation.confirmed'"))
        ).scalar_one_or_none()
        created_metric = metric_id is None
        if created_metric:
            metric = UsageMetric(code=f"metric-{suffix}", name="Metric", event_type="reservation.confirmed", unit="event")
            session.add(metric)
            await session.flush()
            metric_id = metric.id
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            period = BillingPeriod(tenant_id=t1, year=2026, month=12, created_by=u1)
            session.add(period)
            await session.flush()
            event = OutboxEvent(
                tenant_id=t1,
                event_type="reservation.confirmed",
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="reservation",
                aggregate_id=uuid.uuid4(),
            )
            failed_event = OutboxEvent(
                tenant_id=t1,
                event_type="test.failed",
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="test",
                aggregate_id=uuid.uuid4(),
                status="failed",
                next_attempt_at=datetime.now(timezone.utc),
            )
            dead_event = OutboxEvent(
                tenant_id=t1,
                event_type="test.dead",
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="test",
                aggregate_id=uuid.uuid4(),
                status="dead_letter",
                dead_letter_reason="exhausted",
                attempts=5,
            )
            session.add_all([event, failed_event, dead_event])
            await session.flush()
            failed_id = failed_event.event_id
            dead_event_id = dead_event.event_id
            dead_letter = OutboxDeadLetter(
                tenant_id=t1,
                event_id=dead_event.event_id,
                reason="exhausted",
                dead_lettered_at=datetime.now(timezone.utc),
            )
            session.add(dead_letter)
            await session.flush()
            dead_letter_id = dead_letter.id
            session.add(
                UsageRecord(
                    tenant_id=t1,
                    billing_period_id=period.id,
                    metric_id=metric_id,
                    event_id=event.event_id,
                    event_type="reservation.confirmed",
                    aggregate_type="reservation",
                    aggregate_id=uuid.uuid4(),
                    occurred_at=datetime.now(timezone.utc),
                    unit="event",
                )
            )
            connection = IntegrationConnection(tenant_id=t1, provider="payment_processor", name="Main", created_by=u1)
            session.add(connection)
            await session.flush()
            endpoint = WebhookEndpoint(
                tenant_id=t1,
                integration_connection_id=connection.id,
                endpoint_url="https://example.com/hook",
                secret_ref="secrets/webhook/main",
                created_by=u1,
            )
            session.add(endpoint)
            await session.flush()
            session.add(WebhookDelivery(tenant_id=t1, event_id=event.event_id, endpoint_id=endpoint.id))
            template = NotificationTemplate(
                tenant_id=t1,
                code="WELCOME",
                name="Welcome",
                channel="email",
                subject_template="Hi",
                body_template="Hello",
                created_by=u1,
            )
            session.add(template)
            await session.flush()
            notification = Notification(
                tenant_id=t1,
                template_id=template.id,
                event_id=event.event_id,
                recipient_code="guest@example.com",
                created_by=u1,
            )
            session.add(notification)
            await session.flush()
            session.add(NotificationDelivery(tenant_id=t1, notification_id=notification.id, channel="email"))
            session.add(
                PlatformAuditLog(
                    tenant_id=t1,
                    action_code="test.action",
                    performed_at=datetime.now(timezone.utc),
                    result="success",
                    actor_id=u1,
                )
            )
            event_id, endpoint_id = event.event_id, endpoint.id
            connection_id = connection.id
            permission_ids = []
            for code in (
                "integrations.connection.read",
                "integrations.connection.manage",
                "integrations.log.read",
                "notifications.send",
                "integrations.outbox.read",
                "integrations.outbox.retry",
                "notifications.template.read",
                "notifications.template.manage",
                "integrations.webhook.read",
                "integrations.webhook.manage",
            ):
                permission = (
                    await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})
                ).scalar_one_or_none()
                if permission is None:
                    row = Permission(code=code, module_code="N")
                    session.add(row)
                    await session.flush()
                    permission = row.id
                permission_ids.append(permission)
            role = Role(tenant_id=t1, code="integrator", name="Integrator", created_by=u1)
            membership = TenantMembership(tenant_id=t1, user_id=u1, status="active", created_by=u1)
            session.add_all([role, membership])
            await session.flush()
            for permission_id in permission_ids:
                session.add(RolePermission(tenant_id=t1, role_id=role.id, permission_id=permission_id, created_by=u1))
            session.add(
                TenantMembershipRole(
                    tenant_id=t1,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=u1,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            membership_id = membership.id
            notification_id = notification.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    WebhookDelivery(
                        tenant_id=t1,
                        event_id=event_id,
                        endpoint_id=endpoint_id,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    OutboxDeadLetter(
                        tenant_id=t1,
                        event_id=event_id,
                        reason="first",
                        dead_lettered_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()
                session.add(
                    OutboxDeadLetter(
                        tenant_id=t1,
                        event_id=event_id,
                        reason="second",
                        dead_lettered_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                await session.execute(text("UPDATE integrations.outbox_event SET status = 'published'"))

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(NotificationDelivery(tenant_id=t1, notification_id=notification_id, channel="email"))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(NotificationDelivery(tenant_id=t1, notification_id=notification_id, channel="sms", status="dead_letter"))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PlatformAuditLog(
                        tenant_id=t1,
                        action_code="test.action",
                        performed_at=datetime.now(timezone.utc),
                        result="maybe",
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            events = (await session.execute(text("SELECT count(*) FROM integrations.outbox_event"))).scalar_one()
            assert events == 3
            usage = (await session.execute(text("SELECT count(*) FROM billing.usage_record"))).scalar_one()
            assert usage == 1
            deliveries = (await session.execute(text("SELECT count(*) FROM integrations.webhook_delivery"))).scalar_one()
            assert deliveries == 1
            notification_deliveries = (await session.execute(text("SELECT count(*) FROM notifications.notification_delivery"))).scalar_one()
            assert notification_deliveries == 1
            audit_rows = (await session.execute(text("SELECT count(*) FROM audit.platform_audit_log"))).scalar_one()
            assert audit_rows == 1

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"X-Tenant-Id": str(t1), "X-Membership-Id": str(membership_id)}
            listed = await client.get("/api/v1/outbox-events", headers=headers)
            assert listed.status_code == 200
            assert len(listed.json()) == 3
            retried = await client.post(f"/api/v1/outbox-events/{failed_id}/retry", headers=headers)
            assert retried.status_code == 200
            assert retried.json()["status"] == "pending"
            conflict = await client.post(f"/api/v1/outbox-events/{event_id}/retry", headers=headers)
            assert conflict.status_code == 409
            undone_failed = await client.post(f"/api/v1/outbox-events/{failed_id}/retry/undo", headers=headers)
            assert undone_failed.status_code == 200
            assert undone_failed.json()["status"] == "failed"
            dead = await client.get("/api/v1/dead-letters", headers=headers)
            assert dead.status_code == 200
            summary = await client.get("/api/v1/outbox-events/summary", headers=headers)
            assert summary.status_code == 200
            assert summary.json()["dead_letter"] == 1
            monitored = await _monitor_outbox()
            assert monitored["dead_letter"] >= 1
            retried_dead = await client.post(f"/api/v1/dead-letters/{dead_letter_id}/retry", headers=headers)
            assert retried_dead.status_code == 200
            assert retried_dead.json() == {"event_id": str(dead_event_id), "status": "pending"}
            retried_again = await client.post(f"/api/v1/dead-letters/{dead_letter_id}/retry", headers=headers)
            assert retried_again.status_code == 409
            undone = await client.post(f"/api/v1/outbox-events/{dead_event_id}/retry/undo", headers=headers)
            assert undone.status_code == 200
            assert undone.json()["status"] == "dead_letter"
            undo_again = await client.post(f"/api/v1/outbox-events/{dead_event_id}/retry/undo", headers=headers)
            assert undo_again.status_code == 409
            missing_undo = await client.post(
                "/api/v1/outbox-events/00000000-0000-0000-0000-000000000000/retry/undo", headers=headers
            )
            assert missing_undo.status_code == 404
            missing_dead = await client.post(
                "/api/v1/dead-letters/00000000-0000-0000-0000-000000000000/retry", headers=headers
            )
            assert missing_dead.status_code == 404

            new_connection = await client.post(
                "/api/v1/integration-connections",
                json={"provider": "email_sms", "name": "Second"},
                headers=headers,
            )
            assert new_connection.status_code == 201
            duplicate_connection = await client.post(
                "/api/v1/integration-connections",
                json={"provider": "email_sms", "name": "Second"},
                headers=headers,
            )
            assert duplicate_connection.status_code == 409
            connections = await client.get("/api/v1/integration-connections", headers=headers)
            assert len(connections.json()) == 2
            logs = await client.get("/api/v1/integration-logs", headers=headers)
            assert logs.status_code == 200
            deliveries = await client.get("/api/v1/webhook-deliveries", headers=headers)
            assert len(deliveries.json()) == 1
            inbox = await client.get("/api/v1/notifications", headers=headers)
            assert inbox.status_code == 200
            assert any(row["id"] == str(notification_id) for row in inbox.json())
            capped = await client.get("/api/v1/notifications?limit=1", headers=headers)
            assert len(capped.json()) == 1
            marked = await client.post(f"/api/v1/notifications/{notification_id}/read", headers=headers)
            assert marked.status_code == 200
            assert marked.json()["read_at"]
            inbox_after = await client.get("/api/v1/notifications", headers=headers)
            assert all(row["read_at"] for row in inbox_after.json())
            missing = await client.post(
                "/api/v1/notifications/00000000-0000-0000-0000-000000000000/read", headers=headers
            )
            assert missing.status_code == 404

            template = await client.post(
                "/api/v1/notification-templates",
                json={
                    "code": "API-WELCOME",
                    "name": "Welcome",
                    "channel": "email",
                    "subject_template": "Hi {name}",
                    "body_template": "Welcome {name}",
                },
                headers=headers,
            )
            assert template.status_code == 201, template.text
            duplicate_template = await client.post(
                "/api/v1/notification-templates",
                json={
                    "code": "API-WELCOME",
                    "name": "Welcome",
                    "channel": "email",
                    "subject_template": "Hi",
                    "body_template": "Welcome",
                },
                headers=headers,
            )
            assert duplicate_template.status_code == 409
            bad_channel = await client.post(
                "/api/v1/notification-templates",
                json={
                    "code": "PUSH",
                    "name": "Push",
                    "channel": "push",
                    "subject_template": "Hi",
                    "body_template": "Hi",
                },
                headers=headers,
            )
            assert bad_channel.status_code == 422
            templates = await client.get("/api/v1/notification-templates", headers=headers)
            assert len(templates.json()) == 2

            created_notification = await client.post(
                "/api/v1/notifications",
                json={
                    "template_id": template.json()["id"],
                    "recipient_code": "guest@example.com",
                    "payload": {"name": "Ada"},
                },
                headers=headers,
            )
            assert created_notification.status_code == 201
            delivered = await client.post(
                f"/api/v1/notifications/{created_notification.json()['notification_id']}/deliver", headers=headers
            )
            assert delivered.status_code == 200
            assert delivered.json()["status"] == "sent"

            endpoint_payload = {
                "integration_connection_id": str(connection_id),
                "endpoint_url": "https://example.org/hook",
                "secret_ref": "secrets/hook/second",
            }
            endpoint = await client.post("/api/v1/webhook-endpoints", json=endpoint_payload, headers=headers)
            assert endpoint.status_code == 201, endpoint.text
            duplicate_endpoint = await client.post("/api/v1/webhook-endpoints", json=endpoint_payload, headers=headers)
            assert duplicate_endpoint.status_code == 409
            endpoints = await client.get("/api/v1/webhook-endpoints", headers=headers)
            assert len(endpoints.json()) == 2

        async with tenant_session(t2) as session:
            events = (await session.execute(text("SELECT count(*) FROM integrations.outbox_event"))).scalar_one()
            assert events == 0
            audit_rows = (await session.execute(text("SELECT count(*) FROM audit.platform_audit_log"))).scalar_one()
            assert audit_rows == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
                await session.execute(delete(PlatformAuditLog).where(PlatformAuditLog.tenant_id == tenant_id))
                await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
                for model in (NotificationDelivery, Notification, NotificationTemplate, WebhookDelivery, WebhookEndpoint, IntegrationConnection, OutboxDeadLetter, UsageRecord, OutboxEvent):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(BillingPeriod).where(BillingPeriod.tenant_id == tenant_id))
                for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            if created_metric:
                await session.execute(delete(UsageMetric).where(UsageMetric.id == metric_id))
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


def test_integrations_outbox() -> None:
    asyncio.run(_run())
