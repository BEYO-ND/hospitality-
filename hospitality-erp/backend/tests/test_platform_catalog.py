"""Tests for the platform catalog tables.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.platform import Module, Plan, PlanModule, PlatformAdmin, PlatformSetting, UsageMetric


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    user_id = uuid.uuid4()
    plan_id = module_id = None
    async with get_session_factory()() as session:
        session.add(User(id=user_id, email=f"platform-{suffix}@example.com", display_name="Platform User"))
        await session.commit()

    try:
        async with get_session_factory()() as session:
            plan = Plan(code=f"starter-{suffix}", name="Starter", billing_interval="monthly")
            module = Module(code=f"pms-{suffix}", name="PMS", is_core=True)
            session.add_all([plan, module])
            await session.flush()
            session.add(PlanModule(plan_id=plan.id, module_id=module.id))
            session.add(UsageMetric(code=f"reservation-{suffix}", name="Reservation", event_type=f"test.event.{suffix}", unit="event"))
            session.add(PlatformSetting(key=f"support_email-{suffix}", value={"value": "support@example.com"}))
            session.add(PlatformAdmin(user_id=user_id, created_by=user_id))
            await session.commit()
            plan_id, module_id = plan.id, module.id

        async with get_session_factory()() as session:
            with pytest.raises(IntegrityError):
                session.add(PlanModule(plan_id=plan_id, module_id=module_id))
                await session.flush()
            await session.rollback()

        async with get_session_factory()() as session:
            with pytest.raises(IntegrityError):
                session.add(PlatformAdmin(user_id=user_id, created_by=user_id))
                await session.flush()
            await session.rollback()

        async with get_session_factory()() as session:
            with pytest.raises(IntegrityError):
                session.add(UsageMetric(code=f"reservation-{suffix}", name="Duplicate", event_type="x", unit="event"))
                await session.flush()
            await session.rollback()
    finally:
        async with get_session_factory()() as session:
            await session.execute(delete(PlatformAdmin).where(PlatformAdmin.user_id == user_id))
            if plan_id is not None:
                await session.execute(delete(PlanModule).where(PlanModule.plan_id == plan_id))
                await session.execute(delete(Plan).where(Plan.id == plan_id))
            if module_id is not None:
                await session.execute(delete(Module).where(Module.id == module_id))
            await session.execute(delete(UsageMetric).where(UsageMetric.code == f"reservation-{suffix}"))
            await session.execute(delete(PlatformSetting).where(PlatformSetting.key == f"support_email-{suffix}"))
            await session.execute(delete(User).where(User.id == user_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_platform_catalog_constraints() -> None:
    asyncio.run(_run())
