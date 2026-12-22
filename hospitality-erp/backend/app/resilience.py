"""Timeouts and circuit breakers for outbound calls.

Every call gets a hard deadline. Repeated failures against the same target open
a breaker, which then fails fast for a cooldown instead of piling up timeouts.
"""
import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

from app.settings import get_settings

logger = logging.getLogger(__name__)

T = TypeVar("T")


class CircuitOpen(Exception):
    """The breaker is open: the target is failing, skip the call."""


class CircuitBreaker:
    """Closed -> open after repeated failures -> half-open after a cooldown."""

    def __init__(
        self,
        *,
        failure_threshold: int = 5,
        reset_timeout_seconds: float = 60,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.reset_timeout_seconds = reset_timeout_seconds
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> str:
        if self._opened_at is None:
            return "closed"
        if self._clock() - self._opened_at >= self.reset_timeout_seconds:
            return "half-open"
        return "open"

    def before_call(self) -> None:
        if self.state == "open":
            remaining = self.reset_timeout_seconds - (self._clock() - self._opened_at)
            raise CircuitOpen(f"Circuit open; retry in {max(remaining, 0):.0f}s")

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        # A failed half-open trial re-opens immediately.
        if self.state != "closed" or self._failures >= self.failure_threshold:
            self._opened_at = self._clock()
            self._failures = 0
            logger.warning("Circuit opened for %.0fs after repeated failures", self.reset_timeout_seconds)


_breakers: dict[str, CircuitBreaker] = {}


def breaker_for(key: str) -> CircuitBreaker:
    breaker = _breakers.get(key)
    if breaker is None:
        settings = get_settings()
        breaker = CircuitBreaker(
            failure_threshold=settings.circuit_breaker_failure_threshold,
            reset_timeout_seconds=settings.circuit_breaker_reset_seconds,
        )
        _breakers[key] = breaker
    return breaker


def reset_breakers() -> None:
    """Drop all breakers (used by tests)."""
    _breakers.clear()


async def call_with_timeout(
    operation: Callable[[], Awaitable[T]],
    *,
    timeout_seconds: float,
    breaker_key: str | None = None,
) -> T:
    """Run ``operation`` with a hard deadline and an optional circuit breaker."""
    breaker = breaker_for(breaker_key) if breaker_key is not None else None
    if breaker is not None:
        breaker.before_call()
    try:
        async with asyncio.timeout(timeout_seconds):
            result = await operation()
    except Exception:
        if breaker is not None:
            breaker.record_failure()
        raise
    else:
        if breaker is not None:
            breaker.record_success()
        return result
