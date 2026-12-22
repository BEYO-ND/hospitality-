"""Dependency probes used by the readiness endpoint.

Each probe is short-lived and fails closed: a timeout or connection error is
reported as "not ready" without leaking hosts or credentials.
"""
import asyncio

from redis.asyncio import Redis
from sqlalchemy import text

from app.db import get_session_factory
from app.settings import get_settings

PROBE_TIMEOUT_SECONDS = 3.0


async def check_database() -> bool:
    try:
        async with asyncio.timeout(PROBE_TIMEOUT_SECONDS):
            async with get_session_factory()() as session:
                await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def check_redis() -> bool:
    client = None
    try:
        client = Redis.from_url(
            get_settings().redis_url,
            socket_connect_timeout=PROBE_TIMEOUT_SECONDS,
            socket_timeout=PROBE_TIMEOUT_SECONDS,
        )
        return bool(await client.ping())
    except Exception:
        return False
    finally:
        if client is not None:
            try:
                await client.aclose()
            except Exception:
                pass
