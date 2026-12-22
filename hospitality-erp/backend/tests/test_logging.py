"""Structured logging: JSON lines with the request id attached."""
import json
import logging
import sys

from fastapi.testclient import TestClient

from app.logging_config import (
    JsonFormatter,
    configure_logging,
    current_request_id,
    reset_correlation_id,
    reset_request_id,
    set_correlation_id,
    set_request_id,
)
from app.main import app


def _record(**extra) -> logging.LogRecord:
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "hello", None, None)
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_json_formatter_includes_request_id_from_context() -> None:
    token = set_request_id("req-1")
    try:
        payload = json.loads(JsonFormatter().format(_record()))
    finally:
        reset_request_id(token)
    assert payload["request_id"] == "req-1"
    assert payload["message"] == "hello"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "test"
    assert "timestamp" in payload


def test_json_formatter_includes_access_fields() -> None:
    record = _record(method="GET", path="/api/v1/x", status_code=200, duration_ms=1.5)
    payload = json.loads(JsonFormatter().format(record))
    assert payload["method"] == "GET"
    assert payload["path"] == "/api/v1/x"
    assert payload["status_code"] == 200
    assert payload["duration_ms"] == 1.5


def test_json_formatter_includes_exception_traceback() -> None:
    record = _record()
    try:
        raise ValueError("boom")
    except ValueError:
        record.exc_info = sys.exc_info()
    payload = json.loads(JsonFormatter().format(record))
    assert "ValueError: boom" in payload["exception"]


def test_configure_logging_is_idempotent() -> None:
    configure_logging()
    configure_logging()
    marked = [
        handler for handler in logging.getLogger().handlers if getattr(handler, "_hospitality_json_handler", False)
    ]
    assert len(marked) == 1


def test_configure_logging_disables_duplicate_uvicorn_access_logs() -> None:
    configure_logging()
    access_logger = logging.getLogger("uvicorn.access")
    assert access_logger.disabled is True
    assert access_logger.propagate is False


def test_request_is_logged_with_request_id(caplog) -> None:
    caplog.set_level(logging.INFO)
    TestClient(app).get("/health", headers={"X-Request-ID": "trace-1"})
    records = [record for record in caplog.records if record.name == "app.request"]
    assert records
    record = records[-1]
    assert record.request_id == "trace-1"
    assert record.method == "GET"
    assert record.path == "/health"
    assert record.status_code == 200
    assert record.duration_ms >= 0


def test_request_id_context_is_reset_after_request() -> None:
    TestClient(app).get("/health")
    assert current_request_id() is None


def test_json_formatter_includes_correlation_id() -> None:
    token = set_correlation_id("operation-42")
    try:
        payload = json.loads(JsonFormatter().format(_record()))
    finally:
        reset_correlation_id(token)
    assert payload["correlation_id"] == "operation-42"


def test_json_formatter_includes_the_release(monkeypatch) -> None:
    from types import SimpleNamespace

    monkeypatch.setattr(
        "app.logging_config.get_settings",
        lambda: SimpleNamespace(log_level="INFO", log_json=True, release="v9.9"),
    )
    configure_logging()
    payload = json.loads(JsonFormatter().format(_record()))
    assert payload["release"] == "v9.9"
