"""Idempotency-Key support: replay, conflict protection and fail-open."""
import uuid

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app import idempotency
from app.idempotency import IdempotentRoute
from app.services.tokens import create_access_token


class _FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.locks: set[str] = set()

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, nx=False, ex=None):
        if nx:
            if key in self.locks:
                return None
            self.locks.add(key)
            return True
        self.values[key] = value
        return True

    async def delete(self, key):
        self.locks.discard(key)
        self.values.pop(key, None)

    async def aclose(self):
        pass


@pytest.fixture
def api(monkeypatch):
    fake = _FakeRedis()
    monkeypatch.setattr(idempotency.Redis, "from_url", lambda *args, **kwargs: fake)
    monkeypatch.setattr(idempotency, "_tenant_id", lambda request: "tenant-1")
    test_app = FastAPI()
    test_app.router.route_class = IdempotentRoute
    calls = []

    @test_app.post("/charge")
    async def charge(payload: dict) -> dict:
        calls.append(payload)
        return {"charge_id": len(calls), "amount": payload["amount"]}

    return TestClient(test_app), calls, fake


def test_repeated_request_is_replayed(api) -> None:
    client, calls, _ = api
    first = client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "k-1"})
    second = client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "k-1"})
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json() == {"charge_id": 1, "amount": 10}
    assert second.headers["Idempotent-Replayed"] == "true"
    assert len(calls) == 1


def test_same_key_with_different_body_is_rejected(api) -> None:
    client, calls, _ = api
    client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "k-1"})
    response = client.post("/charge", json={"amount": 99}, headers={"Idempotency-Key": "k-1"})
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert len(calls) == 1


def test_without_key_requests_execute_normally(api) -> None:
    client, calls, _ = api
    first = client.post("/charge", json={"amount": 10})
    second = client.post("/charge", json={"amount": 10})
    assert first.json()["charge_id"] == 1
    assert second.json()["charge_id"] == 2
    assert len(calls) == 2


def test_no_tenant_context_disables_idempotency(api, monkeypatch) -> None:
    client, calls, _ = api
    monkeypatch.setattr(idempotency, "_tenant_id", lambda request: None)
    client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "k-1"})
    client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "k-1"})
    assert len(calls) == 2


def test_request_already_in_progress_is_rejected(api) -> None:
    client, _, fake = api
    fake.locks.add(idempotency._storage_key("tenant-1", "k-1") + ":lock")
    response = client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "k-1"})
    assert response.status_code == 409
    assert response.json()["code"] == "conflict"


def test_redis_outage_fails_open(api, monkeypatch) -> None:
    client, calls, _ = api

    def _broken(*args, **kwargs):
        raise RuntimeError("redis down")

    monkeypatch.setattr(idempotency.Redis, "from_url", _broken)
    response = client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "k-1"})
    assert response.status_code == 200
    assert len(calls) == 1


def test_overlong_key_is_rejected(api) -> None:
    client, calls, _ = api
    response = client.post("/charge", json={"amount": 10}, headers={"Idempotency-Key": "x" * 201})
    assert response.status_code == 400
    assert len(calls) == 0


def test_tenant_id_comes_from_the_access_token() -> None:
    tenant_id = uuid.uuid4()
    token, _ = create_access_token(
        user_id=uuid.uuid4(),
        tenant_id=tenant_id,
        membership_id=uuid.uuid4(),
        session_id=uuid.uuid4(),
    )
    request = Request(
        {"type": "http", "headers": [(b"authorization", f"Bearer {token}".encode())]}
    )
    assert idempotency._tenant_id(request) == str(tenant_id)
    assert idempotency._tenant_id(Request({"type": "http", "headers": []})) is None
