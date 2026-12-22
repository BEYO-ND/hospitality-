"""Startup migration guard: serve only when the schema matches the code."""
import asyncio
from types import SimpleNamespace

import pytest

from app import startup


@pytest.fixture
def disposed(monkeypatch):
    from app import main

    calls = []

    async def _dispose() -> None:
        calls.append(True)

    monkeypatch.setattr(main, "dispose_engine", _dispose)
    return calls


@pytest.fixture
def bootstrapped(monkeypatch):
    from app import main

    calls = []

    async def _bootstrap() -> None:
        calls.append(True)

    monkeypatch.setattr(main, "bootstrap_from_settings", _bootstrap)
    return calls


def test_expected_head_is_independent_of_cwd(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    head = startup.expected_head()
    assert head
    assert head == startup.expected_head()


def test_verify_migrations_passes_when_database_is_at_head(monkeypatch) -> None:
    monkeypatch.setattr(startup, "expected_head", lambda: "abc123")

    async def _current() -> str:
        return "abc123"

    monkeypatch.setattr(startup, "current_database_revision", _current)
    asyncio.run(startup.verify_migrations())


def test_verify_migrations_fails_when_database_is_behind(monkeypatch) -> None:
    monkeypatch.setattr(startup, "expected_head", lambda: "new")

    async def _current() -> str:
        return "old"

    monkeypatch.setattr(startup, "current_database_revision", _current)
    with pytest.raises(RuntimeError, match="alembic upgrade head"):
        asyncio.run(startup.verify_migrations())


def test_verify_migrations_fails_when_database_was_never_migrated(monkeypatch) -> None:
    monkeypatch.setattr(startup, "expected_head", lambda: "new")

    async def _current() -> None:
        return None

    monkeypatch.setattr(startup, "current_database_revision", _current)
    with pytest.raises(RuntimeError, match="current=none"):
        asyncio.run(startup.verify_migrations())


def test_verify_migrations_warns_when_database_is_unreachable(monkeypatch, caplog) -> None:
    monkeypatch.setattr(startup, "expected_head", lambda: "new")

    async def _boom() -> str:
        raise OSError("unreachable")

    monkeypatch.setattr(startup, "current_database_revision", _boom)
    asyncio.run(startup.verify_migrations())
    assert "Cannot verify database migrations" in caplog.text
    assert "unreachable" not in caplog.text


def test_verify_migrations_can_be_disabled(monkeypatch) -> None:
    monkeypatch.setattr(
        startup, "get_settings", lambda: SimpleNamespace(check_migrations_on_startup=False)
    )

    def _explode() -> str:
        raise AssertionError("must not check when disabled")

    monkeypatch.setattr(startup, "expected_head", _explode)
    asyncio.run(startup.verify_migrations())


def test_lifespan_runs_the_check(monkeypatch, disposed, bootstrapped) -> None:
    from app import main

    calls = []

    async def _reachable() -> bool:
        return True

    async def _fake() -> None:
        calls.append(True)

    monkeypatch.setattr(main, "wait_for_database", _reachable)
    monkeypatch.setattr(main, "verify_migrations", _fake)

    async def _run() -> None:
        async with main._lifespan(main.app):
            pass

    asyncio.run(_run())
    assert calls == [True]
    assert disposed == [True]
    assert bootstrapped == [True]


def test_lifespan_does_not_bootstrap_when_migrations_fail(monkeypatch, bootstrapped) -> None:
    from app import main

    async def _reachable() -> bool:
        return True

    async def _behind() -> None:
        raise RuntimeError("Database migrations are not up to date")

    monkeypatch.setattr(main, "wait_for_database", _reachable)
    monkeypatch.setattr(main, "verify_migrations", _behind)

    async def _run() -> None:
        with pytest.raises(RuntimeError, match="not up to date"):
            async with main._lifespan(main.app):
                pass

    asyncio.run(_run())
    assert bootstrapped == []


def test_lifespan_skips_the_migration_check_when_database_is_down(monkeypatch, disposed) -> None:
    from app import main

    async def _unreachable() -> bool:
        return False

    def _explode() -> None:
        raise AssertionError("must not check migrations without a database")

    monkeypatch.setattr(main, "wait_for_database", _unreachable)
    monkeypatch.setattr(main, "verify_migrations", _explode)

    async def _run() -> None:
        async with main._lifespan(main.app):
            pass

    asyncio.run(_run())


def test_security_methods_are_registered_by_default() -> None:
    startup.check_security_methods()


@pytest.mark.parametrize(
    ("encryption_method", "password_hash_method", "expected"),
    [
        ("rot13", "scrypt", "HOSPITALITY_ENCRYPTION_METHOD"),
        ("none", "md5", "HOSPITALITY_PASSWORD_HASH_METHOD"),
    ],
)
def test_unknown_security_method_is_fatal(monkeypatch, encryption_method, password_hash_method, expected) -> None:
    monkeypatch.setattr(
        startup,
        "get_settings",
        lambda: SimpleNamespace(
            encryption_method=encryption_method, password_hash_method=password_hash_method
        ),
    )
    with pytest.raises(RuntimeError, match=expected):
        startup.check_security_methods()


def test_lifespan_runs_the_security_check(monkeypatch, disposed) -> None:
    from app import main

    calls = []

    monkeypatch.setattr(main, "check_security_methods", lambda: calls.append(True))

    async def _unreachable() -> bool:
        return False

    monkeypatch.setattr(main, "wait_for_database", _unreachable)

    async def _run() -> None:
        async with main._lifespan(main.app):
            pass

    asyncio.run(_run())
    assert calls == [True]


def test_lifespan_stops_on_an_invalid_security_method(monkeypatch) -> None:
    from app import main

    def _fail() -> None:
        raise RuntimeError("HOSPITALITY_ENCRYPTION_METHOD is not registered")

    monkeypatch.setattr(main, "check_security_methods", _fail)

    async def _run() -> None:
        async with main._lifespan(main.app):
            pass

    with pytest.raises(RuntimeError, match="not registered"):
        asyncio.run(_run())


def _database_settings(*, retries: int = 3, backoff: float = 0.0) -> SimpleNamespace:
    return SimpleNamespace(db_connect_retries=retries, db_connect_backoff_seconds=backoff)


def test_wait_for_database_returns_immediately_when_reachable(monkeypatch) -> None:
    attempts = []

    async def _ok() -> bool:
        attempts.append(True)
        return True

    monkeypatch.setattr(startup, "check_database", _ok)
    monkeypatch.setattr(startup, "get_settings", lambda: _database_settings())
    assert asyncio.run(startup.wait_for_database()) is True
    assert len(attempts) == 1


def test_wait_for_database_retries_with_exponential_backoff(monkeypatch) -> None:
    results = iter([False, False, True])
    delays = []

    async def _check() -> bool:
        return next(results)

    async def _sleep(delay: float) -> None:
        delays.append(delay)

    monkeypatch.setattr(startup, "check_database", _check)
    monkeypatch.setattr(startup, "get_settings", lambda: _database_settings(retries=3, backoff=0.5))
    monkeypatch.setattr(startup.asyncio, "sleep", _sleep)
    assert asyncio.run(startup.wait_for_database()) is True
    assert delays == [0.5, 1.0]


def test_wait_for_database_gives_up_after_the_last_attempt(monkeypatch) -> None:
    attempts = []

    async def _down() -> bool:
        attempts.append(True)
        return False

    monkeypatch.setattr(startup, "check_database", _down)
    monkeypatch.setattr(startup, "get_settings", lambda: _database_settings(retries=3))
    assert asyncio.run(startup.wait_for_database()) is False
    assert len(attempts) == 3


def test_deferred_startup_checks_retry_until_database_is_available(monkeypatch) -> None:
    from app import main

    attempts = iter([False, True])
    calls = []

    async def _wait() -> bool:
        return next(attempts)

    async def _sleep(_delay: float) -> None:
        pass

    async def _verify() -> None:
        calls.append("verify")

    async def _bootstrap() -> None:
        calls.append("bootstrap")

    monkeypatch.setattr(main, "wait_for_database", _wait)
    monkeypatch.setattr(main.asyncio, "sleep", _sleep)
    monkeypatch.setattr(main, "verify_migrations", _verify)
    monkeypatch.setattr(main, "bootstrap_from_settings", _bootstrap)
    asyncio.run(main._retry_startup_checks())
    assert calls == ["verify", "bootstrap"]


def test_worker_waits_for_database_on_start(monkeypatch) -> None:
    from app import worker

    async def _ready() -> bool:
        return True

    monkeypatch.setattr(worker, "wait_for_database", _ready)
    assert worker.check_database_on_worker_start() is True


def test_worker_logs_when_database_is_unreachable(monkeypatch, caplog) -> None:
    from app import worker

    monkeypatch.setattr(worker, "check_database_on_worker_start", lambda: False)
    worker._worker_ready_handler()
    assert "without a reachable database" in caplog.text


def test_lifespan_disposes_the_engine_even_on_error(monkeypatch, disposed) -> None:
    from app import main

    monkeypatch.setattr(main, "check_security_methods", lambda: None)

    async def _unreachable() -> bool:
        return False

    monkeypatch.setattr(main, "wait_for_database", _unreachable)

    async def _run() -> None:
        with pytest.raises(RuntimeError, match="boom"):
            async with main._lifespan(main.app):
                raise RuntimeError("boom")

    asyncio.run(_run())
    assert disposed == [True]


def test_worker_shutdown_disposes_the_engine(monkeypatch) -> None:
    from app import worker

    calls = []

    async def _dispose() -> None:
        calls.append(True)

    monkeypatch.setattr(worker, "dispose_engine", _dispose)
    worker._worker_shutdown_handler()
    assert calls == [True]
