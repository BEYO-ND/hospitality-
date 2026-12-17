"""Celery worker entry point.

The worker dispatches one tenant's outbox in that tenant's verified context and
routes events to the in-process consumers (billing usage and reporting).
"""
import asyncio
import uuid

from celery import Celery

from sqlalchemy import text

from app.db import get_session_factory
from app.models.integrations import OutboxEvent
from app.services.billing import capture_usage
from app.services.reporting import project_event
from app.settings import get_settings
from app.tenant_context import tenant_session
from app.workers.outbox_dispatcher import dispatch_due_events

celery_app = Celery("hospitality", broker=get_settings().redis_url)


async def _dispatch(tenant_id: uuid.UUID) -> dict:
    async with tenant_session(tenant_id) as session:
        async def consume(event: OutboxEvent) -> None:
            stored = await session.get(OutboxEvent, event.event_id)
            if stored is None:
                return
            await capture_usage(session, event=stored)
            await project_event(session, event=stored)

        return await dispatch_due_events(session, consume)


@celery_app.task(name="outbox.dispatch_tenant")
def dispatch_outbox_for_tenant(tenant_id: str) -> dict:
    return asyncio.run(_dispatch(uuid.UUID(tenant_id)))


async def _dispatch_all() -> dict:
    async with get_session_factory()() as session:
        tenants = (
            await session.execute(text("SELECT id FROM tenancy.tenant WHERE status IN ('trial', 'active')"))
        ).scalars().all()
    results = {str(tenant_id): await _dispatch(tenant_id) for tenant_id in tenants}
    return {
        "tenants": len(results),
        "published": sum(item["published"] for item in results.values()),
        "failed": sum(item["failed"] for item in results.values()),
        "dead_lettered": sum(item["dead_lettered"] for item in results.values()),
    }


@celery_app.task(name="outbox.dispatch_all")
def dispatch_all_tenants() -> dict:
    return asyncio.run(_dispatch_all())


celery_app.conf.beat_schedule = {
    "dispatch-outbox": {"task": "outbox.dispatch_all", "schedule": 60.0},
}
