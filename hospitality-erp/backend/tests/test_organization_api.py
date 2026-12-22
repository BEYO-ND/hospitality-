"""API tests for organization and property administration.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.organization import Department, LegalEntity, Organization, Property, PropertyLegalEntity
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "organization.read",
    "organization.create",
    "organization.legal_entity.read",
    "organization.legal_entity.create",
    "property.read",
    "property.create",
    "property.department.read",
    "property.department.create",
    "property.legal_entity.read",
    "property.legal_entity.create",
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
        session.add(Tenant(id=tenant_id, code=f"orgapi-{suffix}", name="Org API Tenant", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"orgapi-{suffix}@example.com", display_name="Org API User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=code.split(".")[0])
                session.add(row)
                await session.flush()
                existing = row.id
            permission_ids.append(existing)
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            role = Role(tenant_id=tenant_id, code="org-admin", name="Org Admin", created_by=user_id)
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
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            no_context = await client.get("/api/v1/organizations")
            assert no_context.status_code == 401

            org = await client.post(
                "/api/v1/organizations",
                json={"code": "group", "name": "Group", "organization_type": "group"},
                headers=headers,
            )
            assert org.status_code == 201
            org_id = org.json()["id"]
            duplicate = await client.post(
                "/api/v1/organizations",
                json={"code": "group", "name": "Group duplicate", "organization_type": "group"},
                headers=headers,
            )
            assert duplicate.status_code == 409

            prop = await client.post(
                "/api/v1/properties",
                json={"organization_id": org_id, "code": "P1", "name": "Property One", "property_type": "hotel"},
                headers=headers,
            )
            assert prop.status_code == 201
            property_id = prop.json()["id"]

            entity = await client.post(
                "/api/v1/legal-entities",
                json={"organization_id": org_id, "code": "LE1", "legal_name": "Legal One LLC"},
                headers=headers,
            )
            assert entity.status_code == 201
            entity_id = entity.json()["id"]

            dept = await client.post(
                f"/api/v1/properties/{property_id}/departments",
                json={"code": "FO", "name": "Front Office", "department_type": "front_office"},
                headers=headers,
            )
            assert dept.status_code == 201
            dept_id = dept.json()["id"]
            child = await client.post(
                f"/api/v1/properties/{property_id}/departments",
                json={
                    "code": "FO-DESK",
                    "name": "Reception",
                    "department_type": "front_office",
                    "parent_department_id": dept_id,
                },
                headers=headers,
            )
            assert child.status_code == 201

            mapping = await client.post(
                f"/api/v1/properties/{property_id}/legal-entity-mappings",
                json={
                    "legal_entity_id": entity_id,
                    "relationship_type": "owned",
                    "is_primary": True,
                    "effective_from": date.today().isoformat(),
                },
                headers=headers,
            )
            assert mapping.status_code == 201
            second_primary = await client.post(
                f"/api/v1/properties/{property_id}/legal-entity-mappings",
                json={
                    "legal_entity_id": entity_id,
                    "relationship_type": "managed",
                    "is_primary": True,
                    "effective_from": date.today().isoformat(),
                },
                headers=headers,
            )
            assert second_primary.status_code == 409

            orgs = await client.get("/api/v1/organizations", headers=headers)
            assert [row["code"] for row in orgs.json()] == ["group"]
            props = await client.get("/api/v1/properties", headers=headers)
            assert [row["code"] for row in props.json()] == ["P1"]
            depts = await client.get(f"/api/v1/properties/{property_id}/departments", headers=headers)
            assert {row["code"] for row in depts.json()} == {"FO", "FO-DESK"}
            all_depts = await client.get("/api/v1/departments", headers=headers)
            assert {row["code"] for row in all_depts.json()} == {"FO", "FO-DESK"}
            assert all(row["property_id"] == str(property_id) for row in all_depts.json())
            mappings = await client.get(f"/api/v1/properties/{property_id}/legal-entity-mappings", headers=headers)
            assert len(mappings.json()) == 1
            entities = await client.get("/api/v1/legal-entities", headers=headers)
            assert [row["code"] for row in entities.json()] == ["LE1"]
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (Department, PropertyLegalEntity, LegalEntity, Property, Organization, TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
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


def test_organization_property_api() -> None:
    asyncio.run(_run())
