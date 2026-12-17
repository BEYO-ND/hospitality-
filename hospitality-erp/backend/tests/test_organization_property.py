"""Integration test: organization and property structure with RLS.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.organization import (
    BusinessRegistration,
    Department,
    LegalEntity,
    Organization,
    OrganizationSetting,
    Property,
    PropertyLegalEntity,
    PropertySetting,
)
from app.models.tenancy import Tenant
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
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"org-one-{suffix}", name="Org One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"org-two-{suffix}", name="Org Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"org-{suffix}@example.com", display_name="Org User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            root = Organization(tenant_id=t1, code="group", name="Group", organization_type="group", created_by=u1)
            session.add(root)
            await session.flush()
            child = Organization(
                tenant_id=t1,
                parent_organization_id=root.id,
                code="hotel-op",
                name="Hotel Operating",
                organization_type="operating",
                created_by=u1,
            )
            session.add(child)
            session.add(OrganizationSetting(tenant_id=t1, organization_id=root.id, key="reporting", value={"level": "group"}))
            await session.flush()

            entity = LegalEntity(
                tenant_id=t1, organization_id=child.id, code="LE-1", legal_name="Hospitality One LLC", created_by=u1
            )
            session.add(entity)
            await session.flush()
            session.add(
                BusinessRegistration(
                    tenant_id=t1,
                    legal_entity_id=entity.id,
                    registration_type="license",
                    registration_number="LIC-1",
                    issued_at=date(2026, 1, 1),
                )
            )

            prop1 = Property(
                tenant_id=t1, organization_id=child.id, code="P1", name="Property One", property_type="hotel", created_by=u1
            )
            prop2 = Property(
                tenant_id=t1, organization_id=child.id, code="P2", name="Property Two", property_type="villa", created_by=u1
            )
            session.add_all([prop1, prop2])
            await session.flush()

            session.add(
                PropertyLegalEntity(
                    tenant_id=t1,
                    property_id=prop1.id,
                    legal_entity_id=entity.id,
                    relationship_type="owned",
                    is_primary=True,
                    effective_from=date(2026, 1, 1),
                )
            )
            session.add(PropertySetting(tenant_id=t1, property_id=prop1.id, key="checkin_time", value={"time": "14:00"}))

            front = Department(
                tenant_id=t1, property_id=prop1.id, code="FO", name="Front Office", department_type="front_office"
            )
            session.add(front)
            await session.flush()
            session.add(
                Department(
                    tenant_id=t1,
                    property_id=prop1.id,
                    parent_department_id=front.id,
                    code="FO-DESK",
                    name="Reception",
                    department_type="front_office",
                )
            )
            prop1_id, prop2_id, entity_id = prop1.id, prop2.id, entity.id

        async with tenant_session(t2) as session:
            session.add(Organization(tenant_id=t2, code="group", name="Other Group", organization_type="group", created_by=u1))

        async with tenant_session(t1) as session:
            orgs = (await session.execute(text("SELECT code FROM organization.organization ORDER BY code"))).scalars().all()
            assert orgs == ["group", "hotel-op"]
            departments = (await session.execute(text("SELECT count(*) FROM property.department"))).scalar_one()
            assert departments == 2
            mapping = (await session.execute(text("SELECT count(*) FROM property.property_legal_entity"))).scalar_one()
            assert mapping == 1
            setting = (await session.execute(text("SELECT value FROM property.property_setting"))).scalar_one()
            assert setting == {"time": "14:00"}

        async with tenant_session(t2) as session:
            orgs = (await session.execute(text("SELECT code FROM organization.organization"))).scalars().all()
            assert orgs == ["group"]
            departments = (await session.execute(text("SELECT count(*) FROM property.department"))).scalar_one()
            assert departments == 0

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    Department(
                        tenant_id=t1,
                        property_id=prop2_id,
                        parent_department_id=front.id,
                        code="WRONG",
                        name="Wrong parent property",
                        department_type="other",
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PropertyLegalEntity(
                        tenant_id=t1,
                        property_id=prop1_id,
                        legal_entity_id=entity_id,
                        relationship_type="managed",
                        is_primary=True,
                        effective_from=date(2026, 2, 1),
                    )
                )
                await session.flush()
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (
                    PropertySetting,
                    Department,
                    PropertyLegalEntity,
                    BusinessRegistration,
                    LegalEntity,
                    Property,
                    OrganizationSetting,
                    Organization,
                ):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == u1))
            await session.execute(delete(Tenant).where(Tenant.id.in_([t1, t2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_organization_and_property_structure() -> None:
    asyncio.run(_run())
