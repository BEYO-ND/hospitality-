"""Structured JSON logging with the current request id attached."""
import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone

from app.settings import get_settings

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
_correlation_id: ContextVar[str | None] = ContextVar("correlation_id", default=None)

_HANDLER_MARKER = "_hospitality_json_handler"
_EXTRA_FIELDS = ("method", "path", "status_code", "duration_ms")
_release: str | None = None


def set_request_id(request_id: str):
    return _request_id.set(request_id)


def reset_request_id(token) -> None:
    _request_id.reset(token)


def current_request_id() -> str | None:
    return _request_id.get()


def set_correlation_id(correlation_id: str):
    return _correlation_id.set(correlation_id)


def reset_correlation_id(token) -> None:
    _correlation_id.reset(token)


def current_correlation_id() -> str | None:
    return _correlation_id.get()


class JsonFormatter(logging.Formatter):
    """One JSON object per line: easy to ship to any log collector."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", None) or current_request_id()
        if request_id:
            payload["request_id"] = request_id
        correlation_id = getattr(record, "correlation_id", None) or current_correlation_id()
        if correlation_id:
            payload["correlation_id"] = correlation_id
        if _release:
            payload["release"] = _release
        for field in _EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """Install one root handler (idempotent) and route uvicorn through it."""
    global _release
    settings = get_settings()
    _release = settings.release
    root = logging.getLogger()
    root.setLevel(getattr(logging, settings.log_level, logging.INFO))
    if not any(getattr(handler, _HANDLER_MARKER, False) for handler in root.handlers):
        handler = logging.StreamHandler(sys.stdout)
        if settings.log_json:
            handler.setFormatter(JsonFormatter())
        else:
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        setattr(handler, _HANDLER_MARKER, True)
        root.addHandler(handler)
    # Uvicorn installs its own handlers before importing the app; let its
    # startup/error messages go through the root handler. Access lines are
    # emitted by our own middleware (with duration and request id), so disable
    # uvicorn's duplicate.
    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.propagate = False
    access_logger.disabled = True
