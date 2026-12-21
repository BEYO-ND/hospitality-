"""Environment-driven application settings."""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="HOSPITALITY_")

    environment: str = "local"
    database_url: str = "postgresql+asyncpg://hospitality:hospitality@localhost:5432/hospitality"
    redis_url: str = "redis://localhost:6379/0"
    max_failed_attempts: int = 5
    lockout_minutes: int = 15
    session_ttl_hours: int = 720
    secret_key: str = "dev-only-change-me-0123456789abcdef"
    access_token_minutes: int = 15
    # Encryption is pluggable: the owner registers new methods and selects them here.
    encryption_method: str = "none"
    password_hash_method: str = "scrypt"
    # Bootstrap defaults for `python -m app.cli create-platform-admin`.
    platform_admin_email: str | None = None
    platform_admin_password: str | None = None
    platform_admin_display_name: str | None = None

    @field_validator("database_url")
    @classmethod
    def _use_asyncpg(cls, value: str) -> str:
        """Accept plain libpq URLs (e.g. from hosted Postgres dashboards) for the async engine."""
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+asyncpg://", 1)
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
