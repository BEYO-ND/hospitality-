"""Environment-driven application settings."""
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env relative to this file, not the current working directory, so the
# same values load whether the process starts in the repository root, in
# backend/, or anywhere else. A backend-local .env overrides the shared one and
# real environment variables override both.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_REPO_ROOT = _BACKEND_DIR.parent

# The value shipped in .env.example: acceptable for local development only.
DEV_SECRET_KEY = "dev-only-change-me-0123456789abcdef"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", _BACKEND_DIR / ".env"),
        env_prefix="HOSPITALITY_",
    )

    environment: str = "local"
    database_url: str = "postgresql+asyncpg://hospitality:hospitality@localhost:5432/hospitality"
    # Fail fast instead of hanging when the configured database is unreachable.
    db_connect_timeout_seconds: int = Field(default=10, gt=0)
    # Retry an unreachable database with exponential backoff before giving up.
    db_connect_retries: int = Field(default=5, ge=1)
    db_connect_backoff_seconds: float = Field(default=0.5, ge=0)
    redis_url: str = "redis://localhost:6379/0"
    max_failed_attempts: int = Field(default=5, gt=0)
    lockout_minutes: int = Field(default=15, ge=0)
    session_ttl_hours: int = Field(default=720, gt=0)
    secret_key: str = DEV_SECRET_KEY
    # Previous key kept during rotation so tokens signed with it still verify.
    secret_key_previous: str | None = None
    access_token_minutes: int = Field(default=15, gt=0)
    # Refuse to serve when the database schema is not at the latest revision.
    check_migrations_on_startup: bool = True
    log_level: str = "INFO"
    log_json: bool = True
    # Release tag attached to logs and error reports.
    release: str = "dev"
    # Optional error monitoring. Without a DSN nothing is sent anywhere.
    sentry_dsn: str | None = None
    sentry_traces_sample_rate: float = Field(default=0.0, ge=0, le=1)
    # Reject request bodies above this size before parsing them.
    max_request_body_bytes: int = Field(default=1_048_576, gt=0)
    # Brute-force protection for the public auth endpoints (fixed window per IP).
    rate_limit_enabled: bool = True
    rate_limit_window_seconds: int = Field(default=60, gt=0)
    rate_limit_login_attempts: int = Field(default=10, gt=0)
    rate_limit_refresh_attempts: int = Field(default=30, gt=0)
    rate_limit_invitation_attempts: int = Field(default=10, gt=0)
    # Replay cached responses for retried writes carrying an Idempotency-Key.
    idempotency_enabled: bool = True
    idempotency_ttl_hours: int = Field(default=24, gt=0)
    idempotency_lock_seconds: int = Field(default=60, gt=0)
    # How POS tips and service charges are shared out (shown on the POS screen).
    pos_tip_distribution: str = "pooled"
    # Shared-tablet cashier sessions are intentionally short.
    pos_session_ttl_minutes: int = Field(default=240, gt=0)
    pos_service_charge_distribution: str = "house"
    # Timeouts and circuit breakers for outbound calls (webhooks, notifications).
    outbound_timeout_seconds: float = Field(default=10.0, gt=0)
    circuit_breaker_failure_threshold: int = Field(default=5, gt=0)
    circuit_breaker_reset_seconds: int = Field(default=60, gt=0)
    # Saturation thresholds that raise an alert in /metrics and the worker monitor.
    db_pool_saturation_threshold: float = Field(default=0.9, gt=0, le=1.0)
    queue_backlog_threshold: int = Field(default=1000, ge=0)
    disk_usage_threshold_percent: float = Field(default=90.0, gt=0, le=100)
    disk_usage_path: str = "/"
    # Extra browser origins allowed to call the API (empty = same origin only).
    cors_origins: list[str] = []
    # Encryption is pluggable: the owner registers new methods and selects them here.
    encryption_method: str = "none"
    password_hash_method: str = "scrypt"
    # Bootstrap defaults for `python -m app.cli create-platform-admin`.
    platform_admin_email: str | None = None
    platform_admin_password: str | None = None
    platform_admin_display_name: str | None = None
    platform_admin_tenant_code: str | None = None

    @field_validator("environment")
    @classmethod
    def _normalize_environment(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("must not be empty (e.g. local, development, staging, production)")
        return value

    @field_validator("database_url")
    @classmethod
    def _use_asyncpg(cls, value: str) -> str:
        """Accept plain libpq URLs (e.g. from hosted Postgres dashboards) for the async engine."""
        value = value.strip()
        if value.startswith("postgres://"):
            value = value.replace("postgres://", "postgresql+asyncpg://", 1)
        elif value.startswith("postgresql://"):
            value = value.replace("postgresql://", "postgresql+asyncpg://", 1)
        parsed = urlsplit(value)
        if parsed.scheme != "postgresql+asyncpg":
            raise ValueError("must be a PostgreSQL URL (postgresql://... or postgres://...)")
        if not parsed.hostname:
            raise ValueError("must include a host")
        return value

    @field_validator("redis_url")
    @classmethod
    def _check_redis_url(cls, value: str) -> str:
        value = value.strip()
        parsed = urlsplit(value)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            raise ValueError("must be a redis:// or rediss:// URL with a host")
        return value

    @field_validator("secret_key")
    @classmethod
    def _check_secret_key(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("secret_key_previous")
    @classmethod
    def _check_previous_secret_key(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("encryption_method", "password_hash_method")
    @classmethod
    def _require_method_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must name a registered method")
        return value

    @field_validator("log_level")
    @classmethod
    def _check_log_level(cls, value: str) -> str:
        value = value.strip().upper()
        if value not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("must be one of DEBUG, INFO, WARNING, ERROR, CRITICAL")
        return value

    @field_validator("pos_tip_distribution")
    @classmethod
    def _check_tip_distribution(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"pooled", "individual"}:
            raise ValueError("must be pooled or individual")
        return value

    @field_validator("pos_service_charge_distribution")
    @classmethod
    def _check_service_distribution(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"house", "staff"}:
            raise ValueError("must be house or staff")
        return value

    @model_validator(mode="after")
    def _reject_dev_secret_outside_local(self) -> "Settings":
        if self.environment != "local":
            for name, value in (
                ("HOSPITALITY_SECRET_KEY", self.secret_key),
                ("HOSPITALITY_SECRET_KEY_PREVIOUS", self.secret_key_previous),
            ):
                if value == DEV_SECRET_KEY:
                    raise ValueError(f"{name} must be changed outside the local environment")
        return self


def _describe_settings_error(exc: ValidationError) -> str:
    """Render a configuration error without echoing values (they may be secrets)."""
    lines = ["Invalid configuration:"]
    for error in exc.errors():
        field = ".".join(str(part) for part in error["loc"]) or "settings"
        env_name = f"HOSPITALITY_{field.upper()}"
        lines.append(f"  - {env_name}: {error['msg']}")
    lines.append(f"Fix {_REPO_ROOT / '.env'} or the environment variables, then retry.")
    return "\n".join(lines)


@lru_cache
def get_settings() -> Settings:
    """Load settings once, refusing to continue with an invalid configuration."""
    try:
        return Settings()
    except ValidationError as exc:
        raise SystemExit(_describe_settings_error(exc)) from None
