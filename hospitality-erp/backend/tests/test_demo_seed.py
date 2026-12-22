"""The demo seed is versioned and safe to re-run."""
import asyncio
import uuid

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.finance import AccountingBook, FinancialPeriod
from app.models.guests import GuestProfile
from app.models.identity import Role, RolePermission, TenantMembership, TenantMembershipRole, User, UserCredential
from app.models.organization import Department, LegalEntity, Organization, Property, PropertyLegalEntity
from app.models.pms import AccommodationCategory, AccommodationUnit, Rate, RatePlan, RatePlanVersion
from app.models.tenancy import Subscription, Tenant, TenantSetting
from app.services.demo_seed import SEED_VERSION, seed_demo
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_code = f"seed-{suffix}"
    email = f"seed-{suffix}@example.com"
    try:
        first = await seed_demo(tenant_code=tenant_code, email=email, password="demo-password")
        assert first["status"] == "created"
        assert first["seed_version"] == SEED_VERSION

        second = await seed_demo(tenant_code=tenant_code, email=email, password="demo-password")
        assert second["status"] == "already_seeded"
        assert second["tenant_id"] == first["tenant_id"]

        async with tenant_session(uuid.UUID(first["tenant_id"])) as session:
            counts = {
                "properties": (await session.execute(text("SELECT count(*) FROM property.property"))).scalar_one(),
                "units": (await session.execute(text("SELECT count(*) FROM pms.accommodation_unit"))).scalar_one(),
                "memberships": (await session.execute(text("SELECT count(*) FROM identity.tenant_membership"))).scalar_one(),
                "subscriptions": (await session.execute(text("SELECT count(*) FROM tenancy.subscription"))).scalar_one(),
                "versions": (
                    await session.execute(text("SELECT count(*) FROM tenancy.tenant_setting WHERE key = 'demo.seed_version'"))
                ).scalar_one(),
            }
        assert counts == {"properties": 1, "units": 1, "memberships": 1, "subscriptions": 1, "versions": 1}
    finally:
        async with get_session_factory()() as session:
            tenant_id = (
                await session.execute(text("SELECT id FROM tenancy.tenant WHERE code = :c"), {"c": tenant_code})
            ).scalar_one_or_none()
            user_id = (
                await session.execute(text("SELECT id FROM identity.user WHERE email = :e"), {"e": email})
            ).scalar_one_or_none()
        if tenant_id is not None:
            async with tenant_session(tenant_id) as session:
                for model in (
                    Rate,
                    RatePlanVersion,
                    RatePlan,
                    AccommodationUnit,
                    AccommodationCategory,
                    FinancialPeriod,
                    AccountingBook,
                    GuestProfile,
                    Department,
                    PropertyLegalEntity,
                    Property,
                    LegalEntity,
                    Organization,
                    TenantMembershipRole,
                    RolePermission,
                    TenantMembership,
                    Role,
                    Subscription,
                    TenantSetting,
                ):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
            async with get_session_factory()() as session:
                if user_id is not None:
                    await session.execute(delete(UserCredential).where(UserCredential.user_id == user_id))
                    await session.execute(delete(User).where(User.id == user_id))
                await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
                await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_demo_seed_is_idempotent() -> None:
    asyncio.run(_run())
