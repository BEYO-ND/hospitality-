"""Redis-backed rate limiting for public endpoints.

A fixed window per client and bucket: the first hit opens the window, later
hits count against it. If Redis is unavailable the request is allowed and a
warning is logged, so an outage of the limiter never locks users out.
"""
import logging
from collections.abc import Callable

from fastapi import HTTPException, Request, status
from redis.asyncio import Redis

from app.settings import get_settings

logger = logging.getLogger(__name__)

# Atomic: count the hit and only the first hit opens the window.
_INCR_WITH_EXPIRY = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return {current, redis.call('TTL', KEYS[1])}
"""


async def check_rate_limit(key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
    """Return (allowed, retry_after_seconds) for one hit on ``key``."""
    client = Redis.from_url(
        get_settings().redis_url,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    try:
        current, ttl = await client.eval(_INCR_WITH_EXPIRY, 1, key, window_seconds)
        if int(current) > limit:
            return False, max(int(ttl), 1)
        return True, 0
    except Exception as exc:
        logger.warning("Rate limiter unavailable (%s); allowing request", type(exc).__name__)
        return True, 0
    finally:
        try:
            await client.aclose()
        except Exception:
            pass


def rate_limit(bucket: str, limit: int) -> Callable:
    """FastAPI dependency limiting one bucket per client address."""

    async def dependency(request: Request) -> None:
        settings = get_settings()
        if not settings.rate_limit_enabled:
            return
        client = request.client.host if request.client else "unknown"
        allowed, retry_after = await check_rate_limit(
            f"rate:{bucket}:{client}",
            limit,
            settings.rate_limit_window_seconds,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Try again later.",
                headers={"Retry-After": str(retry_after)},
            )

    return dependency
