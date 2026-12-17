"""Tests for the identity baseline migration and constraints.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import User, UserCredential


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    async with get_session_factory()() as session:
        user = User(email=email, display_name="Test User")
        session.add(user)
        await session.flush()
        user_id = user.id
        session.add(
            UserCredential(
                user_id=user_id,
                password_hash="not-a-real-hash",
                password_changed_at=datetime.now(timezone.utc),
            )
        )
        await session.commit()

    try:
        async with get_session_factory()() as session:
            with pytest.raises(IntegrityError):
                session.add(User(email=email.upper(), display_name="Case Variant"))
                await session.flush()
            await session.rollback()

        async with get_session_factory()() as session:
            with pytest.raises(IntegrityError):
                session.add(
                    UserCredential(
                        user_id=user_id,
                        password_hash="second",
                        password_changed_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()
            await session.rollback()

        async with get_session_factory()() as session:
            stored = (await session.execute(text("SELECT email FROM identity.\"user\" WHERE id = :id"), {"id": user_id})).scalar_one()
            assert stored == email
    finally:
        async with get_session_factory()() as session:
            await session.execute(delete(UserCredential).where(UserCredential.user_id == user_id))
            await session.execute(delete(User).where(User.id == user_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_identity_baseline_constraints() -> None:
    asyncio.run(_run())
