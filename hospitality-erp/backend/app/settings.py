"""Environment-driven application settings."""
from functools import lru_cache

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


@lru_cache
def get_settings() -> Settings:
    return Settings()
