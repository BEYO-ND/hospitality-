"""First-run platform admin bootstrap from settings."""
import asyncio
import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import text

from app.db import get_engine, get_session_factory
from app.services import bootstrap as bootstrap_module
from app.services.bootstrap import bootstrap_from_settings
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def _settings(**overrides) -> SimpleNamespace:
    values = dict(
        environment="local",
        platform_admin_email=None,
        platform_admin_password=None,
        platform_admin_display_name=None,
        platform_admin_tenant_code=None,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def test_bootstrap_is_skipped_without_credentials(monkeypatch) -> None:
    monkeypatch.setattr(bootstrap_module, "get_settings", lambda: _settings())
    assert asyncio.run(bootstrap_from_settings()) is None


def test_example_credentials_are_refused_outside_local(monkeypatch) -> None:
    monkeypatch.setattr(
        bootstrap_module,
        "get_settings",
        lambda: _settings(
            environment="production",
            platform_admin_email="admin@example.com",
            platform_admin_password="change-me",
        ),
    )
    assert asyncio.run(bootstrap_from_settings()) is None


def test_bootstrap_skips_when_an_admin_exists(monkeypatch) -> None:
    class _Result:
        def scalars(self):
            return self

        def first(self):
            return object()

    class _Session:
        async def execute(self, statement):
            return _Result()

        async def commit(self):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    monkeypatch.setattr(
        bootstrap_module,
        "get_settings",
        lambda: _settings(platform_admin_email="boss@example.com", platform_admin_password="secret"),
    )
    monkeypatch.setattr(bootstrap_module, "get_session_factory", lambda: lambda: _Session())

    def _explode(*args, **kwargs):
        raise AssertionError("must not create a second bootstrap admin")

    monkeypatch.setattr(bootstrap_module, "ensure_platform_admin", _explode)
    assert asyncio.run(bootstrap_from_settings()) is None


def test_bootstrap_failure_is_reported_but_not_raised(monkeypatch) -> None:
    class _Result:
        def scalars(self):
            return self

        def first(self):
            return None

    class _Session:
        async def execute(self, statement):
            return _Result()

        async def commit(self):
            pass

        async def rollback(self):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    monkeypatch.setattr(
        bootstrap_module,
        "get_settings",
        lambda: _settings(platform_admin_email="boss@example.com", platform_admin_password="secret"),
    )
    monkeypatch.setattr(bootstrap_module, "get_session_factory", lambda: lambda: _Session())

    async def _boom(*args, **kwargs):
        raise RuntimeError("database on fire")

    monkeypatch.setattr(bootstrap_module, "ensure_platform_admin", _boom)
    assert asyncio.run(bootstrap_from_settings()) is None
    assert bootstrap_module.bootstrap_status()["last_error"] == "RuntimeError"


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_code = f"boot-{suffix}"
    email = f"boot-{suffix}@example.com"

    try:
        from app.services.bootstrap import ensure_platform_admin as ensure

        async with get_session_factory()() as session:
            first = await ensure(
                session,
                email=email,
                password="secret-password",
                display_name="Bootstrap Admin",
                tenant_code=tenant_code,
            )
            await session.commit()
        assert first["created_user"] is True
        assert first["created_tenant"] is True
        assert first["created_admin"] is True
        assert first["membership_id"]

        async with get_session_factory()() as session:
            second = await ensure(session, email=email, tenant_code=tenant_code)
            await session.commit()
        assert second["created_user"] is False
        assert second["created_admin"] is False
        assert second["platform_admin_id"] == first["platform_admin_id"]

        async with get_session_factory()() as session:
            with pytest.raises(ValueError, match="password"):
                await ensure(
                    session,
                    email=f"missing-{suffix}@example.com",
                    tenant_code=tenant_code,
                )
            await session.rollback()

        async with get_session_factory()() as session:
            tenant_id = (
                await session.execute(text("SELECT id FROM tenancy.tenant WHERE code = :c"), {"c": tenant_code})
            ).scalar_one()
        async with tenant_session(tenant_id) as session:
            membership = (
                await session.execute(text("SELECT status FROM identity.tenant_membership"))
            ).scalar_one()
            assert membership == "active"

        from app import cli as cli_module

        original = cli_module.get_settings
        cli_module.get_settings = lambda: SimpleNamespace(platform_admin_tenant_code=tenant_code)
        try:
            report = await cli_module.admin_status()
        finally:
            cli_module.get_settings = original
        assert any(admin["email"] == email for admin in report["platform_admins"])
        assert report["tenant_exists"] is True
        assert any(row["user_id"] == first["user_id"] for row in report["memberships"])
    finally:
        async with get_session_factory()() as session:
            user_id = (
                await session.execute(text("SELECT id FROM identity.user WHERE email = :e"), {"e": email})
            ).scalar_one_or_none()
            tenant_id = (
                await session.execute(text("SELECT id FROM tenancy.tenant WHERE code = :c"), {"c": tenant_code})
            ).scalar_one_or_none()
            if user_id is not None:
                # Platform-scope audit rows are only deletable by the owner without FORCE RLS.
                await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
                await session.execute(
                    text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable")
                )
                await session.execute(text("DELETE FROM audit.platform_audit_log WHERE actor_id = :u"), {"u": user_id})
                await session.execute(
                    text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable")
                )
                await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
                await session.execute(text("DELETE FROM platform.platform_admin WHERE user_id = :u"), {"u": user_id})
            if tenant_id is not None:
                # Membership and user_session rows live under the tenant's RLS.
                async with bootstrap_module.get_session_factory()() as tenant_db:
                    await tenant_db.execute(
                        text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(tenant_id)}
                    )
                    await tenant_db.execute(
                        text("DELETE FROM identity.user_session WHERE tenant_id = :t"), {"t": tenant_id}
                    )
                    await tenant_db.execute(
                        text("DELETE FROM identity.tenant_membership WHERE tenant_id = :t"), {"t": tenant_id}
                    )
                    await tenant_db.commit()
            if user_id is not None:
                await session.execute(text("DELETE FROM identity.user_credential WHERE user_id = :u"), {"u": user_id})
                await session.execute(text("DELETE FROM identity.user WHERE id = :u"), {"u": user_id})
            if tenant_id is not None:
                await session.execute(text("DELETE FROM tenancy.tenant WHERE id = :t"), {"t": tenant_id})
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_ensure_platform_admin_is_idempotent() -> None:
    asyncio.run(_run())
