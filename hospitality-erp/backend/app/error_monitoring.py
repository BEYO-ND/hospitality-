"""Optional error monitoring (Sentry) with release tags and PII scrubbing.

Nothing is sent anywhere unless HOSPITALITY_SENTRY_DSN is set and the
`sentry-sdk` extra is installed: `pip install -e '.[monitoring]'`.
"""
import logging
from typing import Any

from app.settings import get_settings

logger = logging.getLogger(__name__)

# Event/request keys whose values must never leave the process.
SENSITIVE_KEYS = {
    "authorization",
    "cookie",
    "password",
    "new_password",
    "current_password",
    "refresh_token",
    "access_token",
    "pairing_token",
    "secret",
    "secret_key",
    "token",
    "idempotency-key",
}

REDACTED = "[scrubbed]"


def _scrub_mapping(data: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        if key.lower() in SENSITIVE_KEYS:
            cleaned[key] = REDACTED
        elif isinstance(value, dict):
            cleaned[key] = _scrub_mapping(value)
        elif isinstance(value, (list, tuple)):
            cleaned[key] = [_scrub_mapping(item) if isinstance(item, dict) else item for item in value]
        else:
            cleaned[key] = value
    return cleaned


def scrub_event(event: dict[str, Any], _hint: dict[str, Any] | None = None) -> dict[str, Any]:
    """Drop request bodies, headers, cookies and user PII before sending."""
    request = event.get("request")
    if isinstance(request, dict):
        for key in ("data", "cookies", "headers", "query_string"):
            request.pop(key, None)
    user = event.get("user")
    if isinstance(user, dict):
        event["user"] = {"id": user.get("id")} if user.get("id") else {}
    if isinstance(event.get("extra"), dict):
        event["extra"] = _scrub_mapping(event["extra"])
    return event


def init_error_monitoring() -> bool:
    """Initialize Sentry when configured. Returns whether it was enabled."""
    settings = get_settings()
    if not settings.sentry_dsn:
        return False
    try:
        import sentry_sdk
    except ImportError:
        logger.warning("HOSPITALITY_SENTRY_DSN is set but sentry-sdk is not installed (pip install -e '.[monitoring]')")
        return False
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        release=settings.release,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        send_default_pii=False,
        before_send=scrub_event,
    )
    logger.info("Error monitoring enabled (release=%s)", settings.release)
    return True
