"""Error monitoring: opt-in, release-tagged and PII-scrubbed."""
import sys
from types import SimpleNamespace

from app import error_monitoring
from app.error_monitoring import init_error_monitoring, scrub_event


def test_scrub_removes_request_data_and_user_pii() -> None:
    event = {
        "request": {
            "url": "https://example.test/api/v1/auth/login",
            "data": {"password": "hunter2"},
            "headers": {"Authorization": "Bearer abc"},
            "cookies": {"session": "abc"},
            "query_string": "token=abc",
        },
        "user": {"id": "user-1", "email": "guest@example.com", "ip_address": "1.2.3.4"},
        "extra": {"password": "hunter2", "note": "kept", "nested": {"secret_key": "s"}},
    }
    cleaned = scrub_event(event)
    assert "data" not in cleaned["request"]
    assert "headers" not in cleaned["request"]
    assert "cookies" not in cleaned["request"]
    assert "query_string" not in cleaned["request"]
    assert cleaned["user"] == {"id": "user-1"}
    assert cleaned["extra"]["password"] == "[scrubbed]"
    assert cleaned["extra"]["nested"]["secret_key"] == "[scrubbed]"
    assert cleaned["extra"]["note"] == "kept"


def test_monitoring_is_disabled_without_a_dsn(monkeypatch) -> None:
    monkeypatch.setattr(
        error_monitoring,
        "get_settings",
        lambda: SimpleNamespace(sentry_dsn=None, release="dev", environment="local", sentry_traces_sample_rate=0.0),
    )
    assert init_error_monitoring() is False


def test_monitoring_warns_when_the_sdk_is_missing(monkeypatch, caplog) -> None:
    monkeypatch.setattr(
        error_monitoring,
        "get_settings",
        lambda: SimpleNamespace(
            sentry_dsn="https://example.invalid/1", release="v1", environment="local", sentry_traces_sample_rate=0.0
        ),
    )
    monkeypatch.setitem(sys.modules, "sentry_sdk", None)
    assert init_error_monitoring() is False
    assert "sentry-sdk is not installed" in caplog.text
