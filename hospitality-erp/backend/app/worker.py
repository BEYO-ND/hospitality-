"""Celery worker entry point.

The worker dispatches one tenant's outbox in that tenant's verified context and
routes events to the in-process consumers (billing usage and reporting).
"""
import asyncio
import logging
import uuid

from celery import Celery, Task
from celery.signals import worker_ready, worker_shutdown, worker_shutting_down
from sqlalchemy import text

from app.db import dispose_engine, get_session_factory
from app.logging_config import reset_correlation_id, set_correlation_id
from app.models.integrations import OutboxEvent
from app.monitoring import collect_metrics, evaluate_alerts, record_worker_heartbeat
from app.services.billing import capture_usage
from app.services.integrations import outbox_summary
from app.services.reporting import project_event
from app.settings import get_settings
from app.startup import check_security_methods, wait_for_database
from app.tenant_context import tenant_session
from app.workers.outbox_dispatcher import dispatch_due_events
from app.services.channel_connectors import process_pending_channel_sync_jobs

logger = logging.getLogger(__name__)

celery_app = Celery("hospitality", broker=get_settings().redis_url)
celery_app.conf.update(
    broker_connection_retry_on_startup=True,
    # A task is acknowledged after it runs; a lost worker puts it back on the queue.
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
    # Keep the final state (SUCCESS/FAILURE) of every task inspectable.
    result_backend=get_settings().redis_url,
    result_expires=24 * 3600,
)


class ResilientTask(Task):
    """Bounded retries with exponential backoff, then a loud final failure.

    Celery stops retrying at ``max_retries`` and records the task as FAILURE;
    ``on_failure`` makes that final state visible in the logs as well.
    """

    autoretry_for = (Exception,)
    max_retries = 5
    retry_backoff = 30
    retry_backoff_max = 600
    retry_jitter = True
    acks_late = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(
            "Task %s failed permanently after %d retries (task_id=%s, error=%s)",
            self.name,
            self.request.retries,
            task_id,
            type(exc).__name__,
        )
        super().on_failure(exc, task_id, args, kwargs, einfo)


def check_database_on_worker_start() -> bool:
    """Wait for the database with the same retry policy as the API startup."""
    return asyncio.run(wait_for_database())


@worker_ready.connect
def _worker_ready_handler(**_kwargs) -> None:
    check_security_methods()
    if not check_database_on_worker_start():
        logger.error("Worker is running without a reachable database; tasks will fail until it is back.")


@worker_shutting_down.connect
def _worker_shutting_down_handler(**_kwargs) -> None:
    # Celery's warm shutdown lets in-flight tasks finish before this point.
    logger.info("Worker shutting down; finishing in-flight tasks.")


@worker_shutdown.connect
def _worker_shutdown_handler(**_kwargs) -> None:
    asyncio.run(dispose_engine())
    logger.info("Worker stopped; database connections closed.")


async def _dispatch(tenant_id: uuid.UUID) -> dict:
    async with tenant_session(tenant_id) as session:

        async def consume(event: OutboxEvent) -> None:
            # Workers log under the same correlation id as the request that
            # produced the event.
            token = set_correlation_id(str(event.correlation_id or event.event_id))
            try:
                stored = await session.get(OutboxEvent, event.event_id)
                if stored is None:
                    return
                await capture_usage(session, event=stored)
                await project_event(session, event=stored)
            finally:
                reset_correlation_id(token)

        return await dispatch_due_events(session, consume)


@celery_app.task(name="outbox.dispatch_tenant", base=ResilientTask)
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


@celery_app.task(name="outbox.dispatch_all", base=ResilientTask)
def dispatch_all_tenants() -> dict:
    return asyncio.run(_dispatch_all())


async def _monitor_outbox() -> dict:
    """Count backlog and dead letters per tenant so they show up in the logs."""
    async with get_session_factory()() as session:
        tenants = (
            await session.execute(text("SELECT id FROM tenancy.tenant WHERE status IN ('trial', 'active')"))
        ).scalars().all()
    totals = {"tenants": len(tenants), "dead_letter": 0, "failed": 0, "backlog": 0}
    for tenant_id in tenants:
        async with tenant_session(tenant_id) as session:
            summary = await outbox_summary(session)
        for name in ("dead_letter", "failed", "backlog"):
            totals[name] += summary[name]
    if totals["dead_letter"]:
        logger.warning(
            "Outbox monitor: %d dead-lettered event(s) across %d tenant(s); inspect with GET /api/v1/dead-letters",
            totals["dead_letter"],
            totals["tenants"],
        )
    return totals


@celery_app.task(name="outbox.monitor", base=ResilientTask)
def monitor_outbox() -> dict:
    return asyncio.run(_monitor_outbox())


async def _monitor_system() -> dict:
    snapshot = await collect_metrics()
    alerts = evaluate_alerts(snapshot)
    for alert in alerts:
        logger.warning("System alert: %s", alert)
    return {"alerts": alerts, **snapshot}


@celery_app.task(name="system.monitor", base=ResilientTask)
def monitor_system() -> dict:
    return asyncio.run(_monitor_system())


async def _heartbeat() -> dict:
    recorded = await record_worker_heartbeat()
    return {"worker_heartbeat": recorded}


@celery_app.task(name="system.heartbeat", base=ResilientTask)
def heartbeat() -> dict:
    return asyncio.run(_heartbeat())



async def dispatch_channel_sync_for_tenant(tenant_id: str) -> dict[str, int]:
    tenant_uuid = uuid.UUID(tenant_id)
    async with tenant_session(tenant_uuid) as session:
        counts = await process_pending_channel_sync_jobs(session)
        await session.commit()
        return counts


async def dispatch_channel_sync_all_tenants() -> dict[str, int]:
    tenant_ids = await _active_tenant_ids()
    totals = {"processed": 0, "succeeded": 0, "failed": 0, "dead_letter": 0}
    for tenant_id in tenant_ids:
        try:
            counts = await dispatch_channel_sync_for_tenant(str(tenant_id))
            for key in totals:
                totals[key] += counts.get(key, 0)
        except Exception:  # noqa: BLE001
            continue
    return totals


@celery_app.task(name="channels.dispatch_all")
def _dispatch_channel_sync_all() -> dict[str, int]:
    return asyncio.run(dispatch_channel_sync_all_tenants())

celery_app.conf.beat_schedule = {
    "dispatch-outbox": {"task": "outbox.dispatch_all", "schedule": 60.0},
    "monitor-outbox": {"task": "outbox.monitor", "schedule": 300.0},
    "monitor-system": {"task": "system.monitor", "schedule": 60.0},
    "worker-heartbeat": {"task": "system.heartbeat", "schedule": 30.0},
}
