"""API tests for laundry jobs.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.integrations import OutboxEvent
from app.models.inventory import Category, Item, Uom
from app.models.laundry import (
    Job,
    JobEvent,
    JobLine,
    LinenBatch,
    LinenConditionLog,
    LinenException,
    LinenType,
    Provider,
    ProviderPrice,
)
from app.models.organization import Organization, Property
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "laundry.job.read",
    "laundry.job.create",
    "laundry.job.dispatch",
    "laundry.job.receive",
    "laundry.job.complete",
    "laundry.condition.change",
    "laundry.provider_price.read",
    "laundry.provider_price.create",
    "laundry.linen_type.create",
]


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"lauapi-{suffix}", name="Laundry API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"lauapi-{suffix}@example.com", display_name="Laundry API User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for("laundry"))
                session.add(row)
                await session.flush()
                existing = row.id
            permission_ids.append(existing)
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=user_id)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=user_id)
            session.add(prop)
            await session.flush()
            category = Category(tenant_id=tenant_id, code="LINEN", name="Linen", created_by=user_id)
            uom = Uom(tenant_id=tenant_id, code="EA", name="Each", dimension="quantity")
            session.add_all([category, uom])
            await session.flush()
            item = Item(tenant_id=tenant_id, category_id=category.id, base_uom_id=uom.id, code="SHEET", name="Sheet", created_by=user_id)
            session.add(item)
            await session.flush()
            linen_type = LinenType(tenant_id=tenant_id, inventory_item_id=item.id, code="SHEET", name="Bed Sheet", created_by=user_id)
            provider = Provider(tenant_id=tenant_id, code="PROV", name="Provider", created_by=user_id)
            session.add_all([linen_type, provider])
            await session.flush()
            batch = LinenBatch(tenant_id=tenant_id, property_id=prop.id, linen_type_id=linen_type.id, batch_number="B1", condition_code="clean", quantity=Decimal("10.0000"))
            session.add(batch)
            await session.flush()
            batch_id = batch.id
            role = Role(tenant_id=tenant_id, code="laundry", name="Laundry", created_by=user_id)
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add_all([role, membership])
            await session.flush()
            for permission_id in permission_ids:
                session.add(RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission_id, created_by=user_id))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            property_id, linen_type_id, provider_id, item_id = prop.id, linen_type.id, provider.id, item.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            outsourced_without_provider = await client.post(
                "/api/v1/laundry-jobs",
                json={"property_id": str(property_id), "service_mode": "outsourced", "job_type": "wash"},
                headers=headers,
            )
            assert outsourced_without_provider.status_code == 409

            internal_with_provider = await client.post(
                "/api/v1/laundry-jobs",
                json={"property_id": str(property_id), "service_mode": "internal", "job_type": "wash", "provider_id": str(provider_id)},
                headers=headers,
            )
            assert internal_with_provider.status_code == 409

            new_linen_type = await client.post(
                "/api/v1/laundry/linen-types",
                json={"inventory_item_id": str(item_id), "code": "TOWEL", "name": "Bath Towel", "size": "70x140"},
                headers=headers,
            )
            assert new_linen_type.status_code == 201
            duplicate_linen_type = await client.post(
                "/api/v1/laundry/linen-types",
                json={"inventory_item_id": str(item_id), "code": "TOWEL", "name": "Bath Towel"},
                headers=headers,
            )
            assert duplicate_linen_type.status_code == 409
            linen_types = await client.get("/api/v1/laundry/linen-types", headers=headers)
            assert linen_types.status_code == 200
            assert [row["name"] for row in linen_types.json()] == ["Bath Towel", "Bed Sheet"]

            job = await client.post(
                "/api/v1/laundry-jobs",
                json={"property_id": str(property_id), "service_mode": "outsourced", "job_type": "wash", "provider_id": str(provider_id)},
                headers=headers,
            )
            assert job.status_code == 201
            job_id = job.json()["id"]
            jobs = await client.get("/api/v1/laundry-jobs", headers=headers)
            assert jobs.status_code == 200
            assert len(jobs.json()) == 1

            line = await client.post(
                f"/api/v1/laundry-jobs/{job_id}/lines",
                json={"linen_type_id": str(linen_type_id), "condition_code": "used", "quantity": "5.0000", "unit_cost": "2.0000"},
                headers=headers,
            )
            assert line.status_code == 201
            assert line.json()["total_cost"] == "10.0000"

            early_receive = await client.post(f"/api/v1/laundry-jobs/{job_id}/receive", headers=headers)
            assert early_receive.status_code == 409

            dispatched = await client.post(f"/api/v1/laundry-jobs/{job_id}/dispatch", headers=headers)
            assert dispatched.status_code == 200
            received = await client.post(f"/api/v1/laundry-jobs/{job_id}/receive", headers=headers)
            assert received.status_code == 200
            completed = await client.post(f"/api/v1/laundry-jobs/{job_id}/complete", headers=headers)
            assert completed.status_code == 200
            assert completed.json()["total_cost"] == "10.0000"

            again = await client.post(f"/api/v1/laundry-jobs/{job_id}/complete", headers=headers)
            assert again.status_code == 409

            price = await client.post(
                f"/api/v1/providers/{provider_id}/prices",
                json={"linen_type_id": str(linen_type_id), "unit_price": "1.5000", "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert price.status_code == 201
            duplicate_price = await client.post(
                f"/api/v1/providers/{provider_id}/prices",
                json={"linen_type_id": str(linen_type_id), "unit_price": "2.0000", "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert duplicate_price.status_code == 409
            prices = await client.get(f"/api/v1/providers/{provider_id}/prices", headers=headers)
            assert len(prices.json()) == 1

            allowed = await client.post(
                f"/api/v1/linen-batches/{batch_id}/condition", json={"to_code": "used", "quantity": "2.0000"}, headers=headers
            )
            assert allowed.status_code == 200
            assert allowed.json()["from_code"] == "clean"
            not_allowed = await client.post(
                f"/api/v1/linen-batches/{batch_id}/condition", json={"to_code": "clean", "quantity": "1.0000"}, headers=headers
            )
            assert not_allowed.status_code == 409
            damaged = await client.post(
                f"/api/v1/linen-batches/{batch_id}/condition", json={"to_code": "damaged", "quantity": "1.0000"}, headers=headers
            )
            assert damaged.status_code == 200

        async with tenant_session(tenant_id) as session:
            exceptions = (await session.execute(text("SELECT count(*) FROM laundry.linen_exception"))).scalar_one()
            assert exceptions == 1
            logs = (await session.execute(text("SELECT count(*) FROM laundry.linen_condition_log"))).scalar_one()
            assert logs == 2
            events = (await session.execute(text("SELECT event_type FROM integrations.outbox_event"))).scalars().all()
            assert events == ["laundry.job.completed"]
            job_events = (await session.execute(text("SELECT count(*) FROM laundry.job_event"))).scalar_one()
            assert job_events == 3
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (LinenConditionLog, LinenException, LinenBatch, JobEvent, JobLine, Job, ProviderPrice, Provider, LinenType):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tenant_id))
            for model in (Item, Uom, Category):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
            await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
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


def test_laundry_job_api() -> None:
    asyncio.run(_run())
