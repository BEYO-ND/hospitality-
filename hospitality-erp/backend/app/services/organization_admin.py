"""Organization and property administration services."""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organization import (
    Department,
    LegalEntity,
    Organization,
    Property,
    PropertyLegalEntity,
)
from app.schemas.organization import (
    DepartmentCreate,
    LegalEntityCreate,
    OrganizationCreate,
    PropertyCreate,
    PropertyLegalEntityCreate,
)


async def create_organization(
    session: AsyncSession, *, tenant_id: uuid.UUID, payload: OrganizationCreate, created_by: uuid.UUID
) -> Organization:
    row = Organization(
        tenant_id=tenant_id,
        parent_organization_id=payload.parent_organization_id,
        code=payload.code,
        name=payload.name,
        organization_type=payload.organization_type,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_organizations(session: AsyncSession) -> list[Organization]:
    return list((await session.execute(select(Organization).order_by(Organization.code))).scalars().all())


async def create_legal_entity(
    session: AsyncSession, *, tenant_id: uuid.UUID, payload: LegalEntityCreate, created_by: uuid.UUID
) -> LegalEntity:
    row = LegalEntity(
        tenant_id=tenant_id,
        organization_id=payload.organization_id,
        code=payload.code,
        legal_name=payload.legal_name,
        registration_number=payload.registration_number,
        tax_id=payload.tax_id,
        address=payload.address,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_legal_entities(session: AsyncSession) -> list[LegalEntity]:
    return list((await session.execute(select(LegalEntity).order_by(LegalEntity.code))).scalars().all())


async def create_property(
    session: AsyncSession, *, tenant_id: uuid.UUID, payload: PropertyCreate, created_by: uuid.UUID
) -> Property:
    row = Property(
        tenant_id=tenant_id,
        organization_id=payload.organization_id,
        code=payload.code,
        name=payload.name,
        property_type=payload.property_type,
        timezone=payload.timezone,
        address=payload.address,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_properties(session: AsyncSession) -> list[Property]:
    return list((await session.execute(select(Property).order_by(Property.code))).scalars().all())


async def create_department(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    payload: DepartmentCreate,
) -> Department:
    row = Department(
        tenant_id=tenant_id,
        property_id=property_id,
        parent_department_id=payload.parent_department_id,
        code=payload.code,
        name=payload.name,
        department_type=payload.department_type,
    )
    session.add(row)
    await session.flush()
    return row


async def list_departments(session: AsyncSession, property_id: uuid.UUID) -> list[Department]:
    return list(
        (
            await session.execute(
                select(Department).where(Department.property_id == property_id).order_by(Department.code)
            )
        )
        .scalars()
        .all()
    )


async def create_property_legal_entity(
    session: AsyncSession, *, tenant_id: uuid.UUID, property_id: uuid.UUID, payload: PropertyLegalEntityCreate
) -> PropertyLegalEntity:
    row = PropertyLegalEntity(
        tenant_id=tenant_id,
        property_id=property_id,
        legal_entity_id=payload.legal_entity_id,
        relationship_type=payload.relationship_type,
        is_primary=payload.is_primary,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
    )
    session.add(row)
    await session.flush()
    return row


async def list_property_legal_entities(session: AsyncSession, property_id: uuid.UUID) -> list[PropertyLegalEntity]:
    return list(
        (
            await session.execute(
                select(PropertyLegalEntity)
                .where(PropertyLegalEntity.property_id == property_id)
                .order_by(PropertyLegalEntity.effective_from)
            )
        )
        .scalars()
        .all()
    )


async def list_tenant_departments(session: AsyncSession) -> list[Department]:
    """Every department in the tenant (RLS-scoped), for user assignment pickers."""
    return list((await session.execute(select(Department).order_by(Department.code))).scalars().all())
