"""Saturation metrics: database pool, Celery queue, disk, and threshold alerts."""
import asyncio
from collections import namedtuple
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import monitoring
from app.main import app

Usage = namedtuple("Usage", "total used free")


class _FakePool:
    def size(self) -> int:
        return 10

    def checkedout(self) -> int:
        return 8

    def overflow(self) -> int:
        return 2


class _FakeEngine:
    pool = _FakePool()


class _FakeRedis:
    def __init__(self, depth) -> None:
        self.depth = depth

    async def llen(self, queue: str):
        return self.depth

    async def aclose(self) -> None:
        pass


class _HeartbeatRedis:
    def __init__(self, value=None) -> None:
        self.value = value
        self.stored = None

    async def get(self, key: str):
        return self.value

    async def set(self, key, value, ex=None):
        self.stored = (key, value, ex)
        self.value = value
        return True

    async def aclose(self) -> None:
        pass


def _thresholds(**overrides) -> SimpleNamespace:
    values = dict(
        db_pool_saturation_threshold=0.9,
        queue_backlog_threshold=100,
        disk_usage_threshold_percent=90.0,
        disk_usage_path="/",
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def test_database_pool_metrics(monkeypatch) -> None:
    monkeypatch.setattr(monitoring, "get_engine", lambda: _FakeEngine())
    assert monitoring.database_pool_metrics() == {
        "pool_size": 10,
        "checked_out": 8,
        "overflow": 2,
        "saturation": 0.8,
    }


def test_disk_metrics(monkeypatch) -> None:
    monkeypatch.setattr(monitoring.shutil, "disk_usage", lambda path: Usage(1000, 910, 90))
    monkeypatch.setattr(monitoring, "get_settings", lambda: _thresholds(disk_usage_path="/data"))
    assert monitoring.disk_metrics() == {
        "path": "/data",
        "total_bytes": 1000,
        "used_bytes": 910,
        "free_bytes": 90,
        "used_percent": 91.0,
    }


def test_queue_depth(monkeypatch) -> None:
    monkeypatch.setattr(monitoring.Redis, "from_url", lambda *args, **kwargs: _FakeRedis(7))
    assert asyncio.run(monitoring.queue_depth()) == 7


def test_queue_depth_is_unknown_when_redis_fails(monkeypatch) -> None:
    class _Broken:
        async def llen(self, queue: str):
            raise RuntimeError("redis down")

        async def aclose(self) -> None:
            pass

    monkeypatch.setattr(monitoring.Redis, "from_url", lambda *args, **kwargs: _Broken())
    assert asyncio.run(monitoring.queue_depth()) is None


def test_evaluate_alerts_reports_every_saturated_resource(monkeypatch) -> None:
    monkeypatch.setattr(monitoring, "get_settings", lambda: _thresholds())
    metrics = {
        "database_pool": {"saturation": 0.95, "checked_out": 19, "pool_size": 20},
        "queue": {"depth": 150},
        "disk": {"used_percent": 95.0, "path": "/"},
    }
    alerts = monitoring.evaluate_alerts(metrics)
    assert len(alerts) == 3
    assert any("database pool" in alert for alert in alerts)
    assert any("queue" in alert for alert in alerts)
    assert any("disk" in alert for alert in alerts)


def test_evaluate_alerts_is_quiet_below_thresholds(monkeypatch) -> None:
    monkeypatch.setattr(monitoring, "get_settings", lambda: _thresholds())
    metrics = {
        "database_pool": {"saturation": 0.1},
        "queue": {"depth": 0},
        "disk": {"used_percent": 10.0},
    }
    assert monitoring.evaluate_alerts(metrics) == []


def test_evaluate_alerts_ignores_unknown_queue_depth(monkeypatch) -> None:
    monkeypatch.setattr(monitoring, "get_settings", lambda: _thresholds())
    metrics = {
        "database_pool": {"saturation": 0.0},
        "queue": {"depth": None},
        "disk": {"used_percent": 1.0},
    }
    assert monitoring.evaluate_alerts(metrics) == []


def test_worker_heartbeat_is_alive_when_recent(monkeypatch) -> None:
    monkeypatch.setattr(monitoring.Redis, "from_url", lambda *args, **kwargs: _HeartbeatRedis("1000.0"))
    monkeypatch.setattr(monitoring.time, "time", lambda: 1010.0)
    heartbeat = asyncio.run(monitoring.worker_heartbeat())
    assert heartbeat["alive"] is True
    assert heartbeat["age_seconds"] == 10.0
    assert heartbeat["last_seen"]


@pytest.mark.parametrize("stored", [None, "1000.0", "not-a-timestamp"])
def test_worker_heartbeat_is_dead_when_missing_stale_or_invalid(monkeypatch, stored) -> None:
    monkeypatch.setattr(monitoring.Redis, "from_url", lambda *args, **kwargs: _HeartbeatRedis(stored))
    monkeypatch.setattr(monitoring.time, "time", lambda: 5000.0)
    assert asyncio.run(monitoring.worker_heartbeat())["alive"] is False


def test_worker_heartbeat_is_dead_when_redis_fails(monkeypatch) -> None:
    class _Broken:
        async def get(self, key):
            raise RuntimeError("redis down")

        async def aclose(self):
            pass

    monkeypatch.setattr(monitoring.Redis, "from_url", lambda *args, **kwargs: _Broken())
    assert asyncio.run(monitoring.worker_heartbeat()) == {
        "alive": False,
        "last_seen": None,
        "age_seconds": None,
    }


def test_record_worker_heartbeat_sets_an_expiring_key(monkeypatch) -> None:
    fake = _HeartbeatRedis()
    monkeypatch.setattr(monitoring.Redis, "from_url", lambda *args, **kwargs: fake)
    monkeypatch.setattr(monitoring.time, "time", lambda: 1234.5)
    assert asyncio.run(monitoring.record_worker_heartbeat()) == 1234.5
    assert fake.stored == (monitoring.WORKER_HEARTBEAT_KEY, "1234.5", monitoring.WORKER_HEARTBEAT_TTL_SECONDS)


def test_evaluate_alerts_reports_a_dead_worker(monkeypatch) -> None:
    monkeypatch.setattr(monitoring, "get_settings", lambda: _thresholds())
    metrics = {
        "database_pool": {"saturation": 0.0},
        "queue": {"depth": 0},
        "disk": {"used_percent": 1.0},
        "worker": {"alive": False},
    }
    assert any("worker" in alert for alert in monitoring.evaluate_alerts(metrics))
    metrics["worker"] = {"alive": True}
    assert monitoring.evaluate_alerts(metrics) == []


def test_metrics_endpoint(monkeypatch) -> None:
    async def _snapshot() -> dict:
        return {
            "database_pool": {"saturation": 0.1},
            "queue": {"depth": 1},
            "disk": {"used_percent": 1.0},
        }

    monkeypatch.setattr("app.main.collect_metrics", _snapshot)
    monkeypatch.setattr("app.main.evaluate_alerts", lambda metrics: ["boom"])
    response = TestClient(app).get("/metrics")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["alerts"] == ["boom"]
