"""Startup checks that must pass before the API serves traffic."""
import asyncio
import logging
from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy.ext.asyncio import create_async_engine

from app.health import check_database
from app.security import encryption, passwords
from app.settings import get_settings

logger = logging.getLogger(__name__)

_BACKEND_DIR = Path(__file__).resolve().parent.parent


def check_security_methods() -> None:
    """Fail fast when a configured encryption/hashing method was never registered."""
    settings = get_settings()
    problems = []
    if settings.encryption_method not in encryption.registered_methods():
        available = ", ".join(encryption.registered_methods()) or "none"
        problems.append(
            f"HOSPITALITY_ENCRYPTION_METHOD={settings.encryption_method!r} is not registered (available: {available})"
        )
    if settings.password_hash_method not in passwords.registered_hashers():
        available = ", ".join(passwords.registered_hashers()) or "none"
        problems.append(
            f"HOSPITALITY_PASSWORD_HASH_METHOD={settings.password_hash_method!r} is not registered (available: {available})"
        )
    if problems:
        raise RuntimeError("Invalid security configuration: " + "; ".join(problems))


async def wait_for_database() -> bool:
    """Retry an unreachable database with exponential backoff.

    Returns True as soon as a connection answers and False after the last
    attempt; callers decide whether that is fatal.
    """
    settings = get_settings()
    delay = settings.db_connect_backoff_seconds
    for attempt in range(1, settings.db_connect_retries + 1):
        if await check_database():
            if attempt > 1:
                logger.info("Database reachable after %d attempt(s)", attempt)
            return True
        if attempt == settings.db_connect_retries:
            break
        logger.warning(
            "Database unreachable (attempt %d/%d); retrying in %.1fs",
            attempt,
            settings.db_connect_retries,
            delay,
        )
        if delay:
            await asyncio.sleep(delay)
        delay *= 2
    logger.error(
        "Database unreachable after %d attempt(s); readiness will keep reporting it.",
        settings.db_connect_retries,
    )
    return False


def expected_head() -> str | None:
    """Return the newest revision in migrations/, independent of the working directory."""
    config = Config(str(_BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(_BACKEND_DIR / "migrations"))
    return ScriptDirectory.from_config(config).get_current_head()


async def current_database_revision() -> str | None:
    """Read the applied revision, or None when the database was never migrated."""
    settings = get_settings()
    engine = create_async_engine(
        settings.database_url,
        connect_args={"timeout": settings.db_connect_timeout_seconds},
    )
    try:
        async with engine.connect() as connection:
            return await connection.run_sync(
                lambda sync_connection: MigrationContext.configure(sync_connection).get_current_revision()
            )
    finally:
        await engine.dispose()


async def verify_migrations() -> None:
    """Fail fast when the database schema is not at the latest revision.

    An unreachable database only logs a warning: the readiness endpoint reports
    it, and the API can still start and answer liveness.
    """
    if not get_settings().check_migrations_on_startup:
        return
    head = expected_head()
    try:
        current = await current_database_revision()
    except Exception as exc:
        logger.warning(
            "Cannot verify database migrations (%s). /health/ready will report the database state.",
            type(exc).__name__,
        )
        return
    if current != head:
        raise RuntimeError(
            f"Database migrations are not up to date: current={current or 'none'}, head={head}. "
            f"Run: cd {_BACKEND_DIR} && .venv/bin/alembic upgrade head"
        )
