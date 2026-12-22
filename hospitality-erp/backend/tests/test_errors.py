"""Every API error uses the same envelope and carries a request id."""
import re

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app, create_app


def _client() -> TestClient:
    return TestClient(app)


def _assert_envelope(payload: dict, *, code: str | None = None) -> None:
    assert set(payload) >= {"code", "message", "hint", "request_id"}
    assert isinstance(payload["code"], str) and payload["code"]
    assert isinstance(payload["message"], str) and payload["message"]
    assert isinstance(payload["hint"], str) and payload["hint"]
    assert re.fullmatch(r"[0-9a-zA-Z._-]{1,64}", payload["request_id"])
    if code is not None:
        assert payload["code"] == code


def test_http_errors_use_the_envelope() -> None:
    response = _client().get("/api/v1/reservations")
    assert response.status_code == 401
    payload = response.json()
    _assert_envelope(payload, code="unauthorized")
    assert payload["request_id"] == response.headers["X-Request-ID"]


def test_unknown_route_uses_the_envelope() -> None:
    response = _client().get("/api/v1/does-not-exist")
    assert response.status_code == 404
    _assert_envelope(response.json(), code="not_found")


def test_client_request_id_is_echoed() -> None:
    response = _client().get("/api/v1/reservations", headers={"X-Request-ID": "support-ticket-42"})
    assert response.headers["X-Request-ID"] == "support-ticket-42"
    assert response.json()["request_id"] == "support-ticket-42"


def test_unsafe_request_id_is_replaced() -> None:
    response = _client().get("/api/v1/reservations", headers={"X-Request-ID": "bad id <script>"})
    assert response.headers["X-Request-ID"] != "bad id <script>"
    assert re.fullmatch(r"[0-9a-f]{32}", response.headers["X-Request-ID"])


def test_errors_carry_next_step_guidance() -> None:
    client = _client()
    assert "Sign in" in client.get("/api/v1/reservations").json()["hint"]
    assert "Refresh" in client.get("/api/v1/does-not-exist").json()["hint"]
    assert "fields" in client.post("/api/v1/auth/login", json={}).json()["hint"]


def test_validation_errors_use_the_envelope() -> None:
    response = _client().post("/api/v1/auth/login", json={})
    assert response.status_code == 422
    payload = response.json()
    _assert_envelope(payload, code="validation_error")
    assert payload["message"] == "Request validation failed"
    assert payload["errors"]
    assert any("email" in error["loc"] for error in payload["errors"])


def test_database_errors_are_a_clear_503() -> None:
    test_app = create_app()

    @test_app.get("/db-down")
    async def db_down() -> None:
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    response = TestClient(test_app, raise_server_exceptions=False).get("/db-down")
    assert response.status_code == 503
    payload = response.json()
    _assert_envelope(payload, code="service_unavailable")
    assert "database" in payload["message"].lower()
    assert "connection refused" not in response.text


def test_unhandled_errors_are_generic_and_keep_the_request_id() -> None:
    test_app = create_app()

    @test_app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("sensitive internals")

    client = TestClient(test_app, raise_server_exceptions=False)
    response = client.get("/boom", headers={"X-Request-ID": "trace-me"})
    assert response.status_code == 500
    payload = response.json()
    _assert_envelope(payload, code="internal_error")
    assert payload["request_id"] == "trace-me"
    assert response.headers["X-Request-ID"] == "trace-me"
    assert "request id" in payload["hint"]
    assert "sensitive internals" not in response.text


def test_correlation_id_is_echoed_and_sanitized() -> None:
    client = _client()
    echoed = client.get("/health", headers={"X-Correlation-ID": "operation-42"})
    assert echoed.headers["X-Correlation-ID"] == "operation-42"
    unsafe = client.get("/health", headers={"X-Correlation-ID": "bad id <script>"})
    assert unsafe.headers["X-Correlation-ID"] != "bad id <script>"
