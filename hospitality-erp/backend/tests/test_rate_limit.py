"""Rate limiting: fixed window per client, fail-open when Redis is unavailable."""
import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient

from app import rate_limit
from app.main import app


class _FakeRedis:
    def __init__(self, result):
        self.result = result
        self.closed = False

    async def eval(self, script, numkeys, key, window):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    async def aclose(self):
        self.closed = True


def _patch_redis(monkeypatch, result) -> _FakeRedis:
    fake = _FakeRedis(result)
    monkeypatch.setattr(rate_limit.Redis, "from_url", lambda *args, **kwargs: fake)
    return fake


def _request() -> Request:
    return Request(
        {"type": "http", "method": "POST", "path": "/", "headers": [], "client": ("1.2.3.4", 1234)}
    )


def _settings(*, enabled: bool = True) -> SimpleNamespace:
    return SimpleNamespace(rate_limit_enabled=enabled, rate_limit_window_seconds=60)


def test_check_rate_limit_allows_under_the_limit(monkeypatch) -> None:
    fake = _patch_redis(monkeypatch, [3, 42])
    allowed, retry_after = asyncio.run(rate_limit.check_rate_limit("k", 5, 60))
    assert allowed is True
    assert retry_after == 0
    assert fake.closed


def test_check_rate_limit_blocks_over_the_limit(monkeypatch) -> None:
    _patch_redis(monkeypatch, [6, 42])
    allowed, retry_after = asyncio.run(rate_limit.check_rate_limit("k", 5, 60))
    assert allowed is False
    assert retry_after == 42


def test_check_rate_limit_fails_open_when_redis_is_down(monkeypatch, caplog) -> None:
    _patch_redis(monkeypatch, RuntimeError("redis down"))
    allowed, retry_after = asyncio.run(rate_limit.check_rate_limit("k", 5, 60))
    assert allowed is True
    assert retry_after == 0
    assert "Rate limiter unavailable" in caplog.text


def test_dependency_does_nothing_when_disabled(monkeypatch) -> None:
    monkeypatch.setattr(rate_limit, "get_settings", lambda: _settings(enabled=False))

    async def _explode(*args, **kwargs):
        raise AssertionError("must not call Redis when disabled")

    monkeypatch.setattr(rate_limit, "check_rate_limit", _explode)
    asyncio.run(rate_limit.rate_limit("login", 5)(_request()))


def test_dependency_raises_429_with_retry_after(monkeypatch) -> None:
    monkeypatch.setattr(rate_limit, "get_settings", lambda: _settings())

    async def _deny(key, limit, window):
        return False, 30

    monkeypatch.setattr(rate_limit, "check_rate_limit", _deny)
    with pytest.raises(HTTPException) as excinfo:
        asyncio.run(rate_limit.rate_limit("login", 5)(_request()))
    assert excinfo.value.status_code == 429
    assert excinfo.value.headers == {"Retry-After": "30"}


def test_login_endpoint_returns_429_envelope(monkeypatch) -> None:
    monkeypatch.setattr(rate_limit, "get_settings", lambda: _settings())

    async def _deny(key, limit, window):
        return False, 30

    monkeypatch.setattr(rate_limit, "check_rate_limit", _deny)
    response = TestClient(app).post(
        "/api/v1/auth/login",
        json={"email": "a@example.com", "password": "x", "tenant_code": "demo"},
    )
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "30"
    payload = response.json()
    assert payload["code"] == "too_many_requests"
    assert payload["request_id"] == response.headers["X-Request-ID"]
