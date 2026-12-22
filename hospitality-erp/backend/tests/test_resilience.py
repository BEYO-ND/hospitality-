"""Outbound calls get a deadline and a circuit breaker."""
import asyncio
import time
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app import resilience
from app.models.integrations import OutboxEvent, WebhookDelivery, WebhookEndpoint
from app.resilience import CircuitBreaker, CircuitOpen, call_with_timeout, reset_breakers
from app.services import notifications as notifications_service
from app.services.notifications import deliver_webhook


def test_timeout_stops_a_slow_operation() -> None:
    async def slow() -> None:
        await asyncio.sleep(30)

    started = time.monotonic()
    with pytest.raises(TimeoutError):
        asyncio.run(call_with_timeout(slow, timeout_seconds=0.05))
    assert time.monotonic() - started < 2


def test_breaker_opens_half_opens_and_closes() -> None:
    now = [0.0]
    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=10, clock=lambda: now[0])
    breaker.before_call()
    breaker.record_failure()
    assert breaker.state == "closed"

    breaker.record_failure()
    assert breaker.state == "open"
    with pytest.raises(CircuitOpen):
        breaker.before_call()

    now[0] = 11
    assert breaker.state == "half-open"
    breaker.before_call()
    breaker.record_success()
    assert breaker.state == "closed"


def test_failed_half_open_trial_reopens_the_breaker() -> None:
    now = [0.0]
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=10, clock=lambda: now[0])
    breaker.record_failure()
    now[0] = 11
    assert breaker.state == "half-open"
    breaker.record_failure()
    assert breaker.state == "open"


def test_breakers_are_shared_per_key(monkeypatch) -> None:
    monkeypatch.setattr(
        resilience,
        "get_settings",
        lambda: SimpleNamespace(circuit_breaker_failure_threshold=2, circuit_breaker_reset_seconds=60),
    )
    reset_breakers()
    try:
        assert resilience.breaker_for("a") is resilience.breaker_for("a")
        assert resilience.breaker_for("a") is not resilience.breaker_for("b")
    finally:
        reset_breakers()


def test_call_with_timeout_opens_the_breaker(monkeypatch) -> None:
    monkeypatch.setattr(
        resilience,
        "get_settings",
        lambda: SimpleNamespace(circuit_breaker_failure_threshold=2, circuit_breaker_reset_seconds=60),
    )
    reset_breakers()
    calls = []

    async def failing() -> None:
        calls.append(True)
        raise RuntimeError("target down")

    try:
        for _ in range(2):
            with pytest.raises(RuntimeError):
                asyncio.run(call_with_timeout(failing, timeout_seconds=1, breaker_key="svc"))
        with pytest.raises(CircuitOpen):
            asyncio.run(call_with_timeout(failing, timeout_seconds=1, breaker_key="svc"))
        assert len(calls) == 2
    finally:
        reset_breakers()


class _FakeSession:
    def __init__(self, objects: dict) -> None:
        self.objects = objects
        self.flushed = False

    async def get(self, model, identifier):
        return self.objects.get(identifier)

    async def flush(self) -> None:
        self.flushed = True


def test_webhook_delivery_records_an_open_circuit(monkeypatch) -> None:
    tenant_id, user_id = uuid.uuid4(), uuid.uuid4()
    endpoint = WebhookEndpoint(
        id=uuid.uuid4(),
        tenant_id=tenant_id,
        integration_connection_id=uuid.uuid4(),
        endpoint_url="https://example.com/hook",
        secret_ref="secrets/hook",
        created_by=user_id,
    )
    event = OutboxEvent(
        event_id=uuid.uuid4(),
        tenant_id=tenant_id,
        event_type="reservation.confirmed",
        occurred_at=datetime.now(timezone.utc),
        aggregate_type="reservation",
        aggregate_id=uuid.uuid4(),
        payload={},
    )
    delivery = WebhookDelivery(
        id=uuid.uuid4(), tenant_id=tenant_id, event_id=event.event_id, endpoint_id=endpoint.id, attempts=0
    )
    session = _FakeSession({delivery.id: delivery, endpoint.id: endpoint, event.event_id: event})

    async def _open(*args, **kwargs):
        raise CircuitOpen()

    monkeypatch.setattr(notifications_service, "call_with_timeout", _open)

    async def _send(*args, **kwargs):
        raise AssertionError("must not call the sender while the circuit is open")

    result = asyncio.run(
        deliver_webhook(session, delivery_id=delivery.id, sender=_send, secret_provider=lambda ref: "secret")
    )
    assert result.status == "failed"
    assert result.response_body == "circuit open"
    assert result.attempts == 1
    assert session.flushed
