"""Configuration validation: bad values must stop the process with a clear message."""
import pytest
from pydantic import ValidationError

from app.settings import DEV_SECRET_KEY, Settings, get_settings

VALID_DB = "postgresql+asyncpg://user:pass@localhost:5432/db"


def _settings(**overrides) -> Settings:
    values = {"database_url": VALID_DB, "redis_url": "redis://localhost:6379/0", "secret_key": "x" * 32}
    values.update(overrides)
    return Settings(**values)


def test_plain_postgres_url_is_normalized() -> None:
    settings = _settings(database_url="postgresql://user:pass@localhost:5432/db")
    assert settings.database_url == VALID_DB
    assert _settings(database_url="postgres://user:pass@localhost:5432/db").database_url == VALID_DB


@pytest.mark.parametrize(
    "database_url",
    ["not-a-url", "mysql://user:pass@localhost/db", "postgresql+asyncpg:///db-without-host"],
)
def test_invalid_database_url_is_rejected(database_url: str) -> None:
    with pytest.raises(ValidationError, match="HOSPITALITY_DATABASE_URL|database_url"):
        _settings(database_url=database_url)


@pytest.mark.parametrize("redis_url", ["", "http://localhost:6379", "redis://"])
def test_invalid_redis_url_is_rejected(redis_url: str) -> None:
    with pytest.raises(ValidationError):
        _settings(redis_url=redis_url)


def test_empty_secret_key_is_rejected() -> None:
    with pytest.raises(ValidationError, match="must not be empty"):
        _settings(secret_key="   ")


def test_dev_secret_key_is_rejected_outside_local() -> None:
    with pytest.raises(ValidationError, match="HOSPITALITY_SECRET_KEY"):
        _settings(environment="production", secret_key=DEV_SECRET_KEY)
    # The same value is fine locally.
    _settings(environment="local", secret_key=DEV_SECRET_KEY)


def test_empty_environment_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _settings(environment="   ")


def test_invalid_log_level_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _settings(log_level="LOUD")


@pytest.mark.parametrize(
    "field", ["access_token_minutes", "session_ttl_hours", "max_failed_attempts", "db_connect_timeout_seconds"]
)
def test_non_positive_numbers_are_rejected(field: str) -> None:
    with pytest.raises(ValidationError):
        _settings(**{field: 0})


def test_get_settings_exits_with_readable_message_and_no_secret_value(monkeypatch) -> None:
    marker = "marker-not-for-output"
    monkeypatch.setenv("HOSPITALITY_REDIS_URL", f"http://{marker}:6379")
    get_settings.cache_clear()
    try:
        with pytest.raises(SystemExit) as excinfo:
            get_settings()
    finally:
        get_settings.cache_clear()
    message = str(excinfo.value)
    assert "Invalid configuration" in message
    assert "HOSPITALITY_REDIS_URL" in message
    assert marker not in message
