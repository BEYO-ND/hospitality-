import asyncio

from fastapi.testclient import TestClient

from app.health import check_database, check_redis
from app.main import app


def _client() -> TestClient:
    return TestClient(app)


def test_health() -> None:
    response = _client().get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_live_does_not_touch_dependencies(monkeypatch) -> None:
    def _explode():
        raise AssertionError("liveness must not probe dependencies")

    monkeypatch.setattr("app.main.check_database", _explode)
    monkeypatch.setattr("app.main.check_redis", _explode)
    response = _client().get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


async def _ok() -> bool:
    return True


async def _down() -> bool:
    return False


def test_health_ready_when_dependencies_answer(monkeypatch) -> None:
    monkeypatch.setattr("app.main.check_database", _ok)
    monkeypatch.setattr("app.main.check_redis", _ok)
    response = _client().get("/health/ready")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["checks"] == {"database": True, "redis": True}
    assert "bootstrap" in payload


def test_health_ready_is_503_when_database_is_down(monkeypatch) -> None:
    monkeypatch.setattr("app.main.check_database", _down)
    monkeypatch.setattr("app.main.check_redis", _ok)
    response = _client().get("/health/ready")
    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "not_ready"
    assert payload["checks"] == {"database": False, "redis": True}


def test_health_ready_is_503_when_redis_is_down(monkeypatch) -> None:
    monkeypatch.setattr("app.main.check_database", _ok)
    monkeypatch.setattr("app.main.check_redis", _down)
    response = _client().get("/health/ready")
    assert response.status_code == 503
    assert response.json()["checks"] == {"database": True, "redis": False}


def test_check_database_reports_false_on_error(monkeypatch) -> None:
    def _broken():
        raise RuntimeError("no database")

    monkeypatch.setattr("app.health.get_session_factory", _broken)
    assert asyncio.run(check_database()) is False


def test_check_redis_reports_false_when_ping_fails(monkeypatch) -> None:
    class _FailingRedis:
        async def ping(self):
            raise RuntimeError("no redis")

        async def aclose(self):
            pass

    monkeypatch.setattr("app.health.Redis.from_url", lambda *args, **kwargs: _FailingRedis())
    assert asyncio.run(check_redis()) is False


def test_check_redis_reports_false_when_client_cannot_be_created(monkeypatch) -> None:
    def _broken(*args, **kwargs):
        raise RuntimeError("bad url")

    monkeypatch.setattr("app.health.Redis.from_url", _broken)
    assert asyncio.run(check_redis()) is False
