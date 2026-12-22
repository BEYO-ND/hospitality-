"""Runtime saturation metrics (database pool, Celery queue, disk) and threshold alerts."""
import logging
import shutil
import time
from datetime import datetime, timezone

from redis.asyncio import Redis

from app.db import get_engine
from app.settings import get_settings

logger = logging.getLogger(__name__)

WORKER_HEARTBEAT_KEY = "worker:heartbeat"
WORKER_HEARTBEAT_TTL_SECONDS = 90


def database_pool_metrics() -> dict:
    """Current connection-pool usage; saturation is checked-out over pool size."""
    pool = get_engine().pool
    size = getattr(pool, "size", lambda: 0)()
    checked_out = getattr(pool, "checkedout", lambda: 0)()
    overflow = getattr(pool, "overflow", lambda: 0)()
    return {
        "pool_size": size,
        "checked_out": checked_out,
        "overflow": overflow,
        "saturation": round(checked_out / size, 3) if size else 0.0,
    }


def disk_metrics(path: str | None = None) -> dict:
    target = path or get_settings().disk_usage_path
    usage = shutil.disk_usage(target)
    return {
        "path": target,
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
        "used_percent": round(usage.used / usage.total * 100, 1) if usage.total else 0.0,
    }


async def queue_depth(queue: str = "celery") -> int | None:
    """Pending messages on the Celery queue, or None when Redis is unreachable."""
    client = Redis.from_url(
        get_settings().redis_url,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    try:
        return int(await client.llen(queue))
    except Exception as exc:
        logger.warning("Cannot read queue depth (%s)", type(exc).__name__)
        return None
    finally:
        try:
            await client.aclose()
        except Exception:
            pass


async def record_worker_heartbeat() -> float:
    """Mark the worker alive; the key expires if the worker disappears."""
    client = Redis.from_url(
        get_settings().redis_url,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    timestamp = time.time()
    try:
        await client.set(WORKER_HEARTBEAT_KEY, str(timestamp), ex=WORKER_HEARTBEAT_TTL_SECONDS)
        return timestamp
    finally:
        try:
            await client.aclose()
        except Exception:
            pass


async def worker_heartbeat() -> dict:
    """Whether a worker checked in recently (missing/stale/unknown all mean no)."""
    client = Redis.from_url(
        get_settings().redis_url,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    try:
        raw = await client.get(WORKER_HEARTBEAT_KEY)
    except Exception:
        return {"alive": False, "last_seen": None, "age_seconds": None}
    finally:
        try:
            await client.aclose()
        except Exception:
            pass
    if raw is None:
        return {"alive": False, "last_seen": None, "age_seconds": None}
    try:
        last_seen = float(raw)
    except (TypeError, ValueError):
        return {"alive": False, "last_seen": None, "age_seconds": None}
    age = max(0.0, time.time() - last_seen)
    return {
        "alive": age <= WORKER_HEARTBEAT_TTL_SECONDS,
        "last_seen": datetime.fromtimestamp(last_seen, tz=timezone.utc).isoformat(),
        "age_seconds": round(age, 1),
    }


async def collect_metrics() -> dict:
    return {
        "database_pool": database_pool_metrics(),
        "queue": {"name": "celery", "depth": await queue_depth()},
        "disk": disk_metrics(),
        "worker": await worker_heartbeat(),
    }


def evaluate_alerts(metrics: dict) -> list[str]:
    """Compare one metrics snapshot with the configured thresholds."""
    settings = get_settings()
    alerts: list[str] = []

    pool = metrics.get("database_pool", {})
    if pool.get("saturation", 0) >= settings.db_pool_saturation_threshold:
        alerts.append(
            f"database pool saturated: {pool.get('checked_out')}/{pool.get('pool_size')} checked out"
        )

    depth = metrics.get("queue", {}).get("depth")
    if depth is not None and depth >= settings.queue_backlog_threshold:
        alerts.append(f"celery queue backlog: {depth} pending messages")

    disk = metrics.get("disk", {})
    if disk.get("used_percent", 0) >= settings.disk_usage_threshold_percent:
        alerts.append(f"disk {disk.get('used_percent')}% used at {disk.get('path')}")

    worker = metrics.get("worker")
    if worker is not None and not worker.get("alive", False):
        alerts.append("celery worker heartbeat is stale or missing")

    return alerts
