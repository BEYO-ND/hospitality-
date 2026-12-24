"""Organization, legal entity, property, department and mapping endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.schemas.organization import (
    DepartmentCreate,
    LegalEntityCreate,
    OrganizationCreate,
    PropertyCreate,
    PropertyFinanceSetup,
    PropertyLegalEntityCreate,
)
from app.services import organization_admin as service

router = APIRouter(prefix="/api/v1", tags=["organization"])


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


@router.get("/organizations")
async def list_organizations(
    principal: Annotated[TenantPrincipal, Depends(require_permission("organization.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_organizations(session)
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "organization_type": r.organization_type, "status": r.status}
        for r in rows
    ]


@router.post("/organizations", status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("organization.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_organization(
            session, tenant_id=principal.tenant_id, payload=payload, created_by=principal.user_id
        )
    except IntegrityError:
        raise _conflict("Duplicate code or invalid parent organization")
    return {"id": str(row.id), "code": row.code, "name": row.name}


@router.get("/legal-entities")
async def list_legal_entities(
    principal: Annotated[TenantPrincipal, Depends(require_permission("organization.legal_entity.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_legal_entities(session)
    return [{"id": str(r.id), "code": r.code, "legal_name": r.legal_name, "status": r.status} for r in rows]


@router.post("/legal-entities", status_code=status.HTTP_201_CREATED)
async def create_legal_entity(
    payload: LegalEntityCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("organization.legal_entity.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_legal_entity(
            session, tenant_id=principal.tenant_id, payload=payload, created_by=principal.user_id
        )
    except IntegrityError:
        raise _conflict("Duplicate legal entity code or unknown organization")
    return {"id": str(row.id), "code": row.code, "legal_name": row.legal_name}


@router.get("/properties")
async def list_properties(
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_properties(session)
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "property_type": r.property_type, "status": r.status}
        for r in rows
    ]


@router.post("/properties", status_code=status.HTTP_201_CREATED)
async def create_property(
    payload: PropertyCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_property(
            session, tenant_id=principal.tenant_id, payload=payload, created_by=principal.user_id
        )
    except IntegrityError:
        raise _conflict("Duplicate property code or unknown organization")
    return {"id": str(row.id), "code": row.code, "name": row.name}


@router.get("/departments")
async def list_tenant_departments(
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.department.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_tenant_departments(session)
    return [
        {"id": str(r.id), "property_id": str(r.property_id), "code": r.code, "name": r.name} for r in rows
    ]


@router.get("/properties/{property_id}/departments")
async def list_departments(
    property_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.department.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_departments(session, property_id)
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "parent_department_id": str(r.parent_department_id) if r.parent_department_id else None}
        for r in rows
    ]


@router.post("/properties/{property_id}/departments", status_code=status.HTTP_201_CREATED)
async def create_department(
    property_id: uuid.UUID,
    payload: DepartmentCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.department.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_department(
            session, tenant_id=principal.tenant_id, property_id=property_id, payload=payload
        )
    except IntegrityError:
        raise _conflict("Duplicate department code or parent outside this property")
    return {"id": str(row.id), "code": row.code, "name": row.name}


@router.post("/properties/{property_id}/finance-setup", status_code=status.HTTP_201_CREATED)
async def setup_property_finance(
    property_id: uuid.UUID,
    payload: PropertyFinanceSetup,
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.legal_entity.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    if payload.property_id != property_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Property mismatch")

    from app.models.finance import AccountingBook
    from app.models.organization import PropertyLegalEntity

    existing_mapping = (
        await session.execute(
            select(PropertyLegalEntity).where(
                PropertyLegalEntity.tenant_id == principal.tenant_id,
                PropertyLegalEntity.property_id == property_id,
                PropertyLegalEntity.legal_entity_id == payload.legal_entity_id,
            )
        )
    ).scalars().first()
    if existing_mapping is None:
        existing_mapping = PropertyLegalEntity(
            tenant_id=principal.tenant_id,
            property_id=property_id,
            legal_entity_id=payload.legal_entity_id,
            relationship_type="owned",
            is_primary=True,
            effective_from=payload.effective_from,
        )
        session.add(existing_mapping)
    else:
        existing_mapping.is_primary = True
        existing_mapping.effective_to = None
        existing_mapping.effective_from = payload.effective_from

    existing_book = (
        await session.execute(
            select(AccountingBook).where(
                AccountingBook.tenant_id == principal.tenant_id,
                AccountingBook.legal_entity_id == payload.legal_entity_id,
                AccountingBook.code == payload.accounting_book_code,
            )
        )
    ).scalars().first()
    if existing_book is None:
        existing_book = AccountingBook(
            tenant_id=principal.tenant_id,
            legal_entity_id=payload.legal_entity_id,
            code=payload.accounting_book_code,
            name=payload.accounting_book_name,
            book_type="operational",
            status="active",
            created_by=principal.user_id,
        )
        session.add(existing_book)
    else:
        existing_book.book_type = "operational"
        existing_book.status = "active"

    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate setup or invalid property/legal entity")

    return {
        "property_id": str(property_id),
        "legal_entity_id": str(payload.legal_entity_id),
        "accounting_book_id": str(existing_book.id),
        "status": "operational",
    }


@router.get("/properties/{property_id}/legal-entity-mappings")
async def list_property_legal_entities(
    property_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.legal_entity.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_property_legal_entities(session, property_id)
    return [
        {
            "id": str(r.id),
            "legal_entity_id": str(r.legal_entity_id),
            "relationship_type": r.relationship_type,
            "is_primary": r.is_primary,
            "effective_from": r.effective_from.isoformat(),
            "effective_to": r.effective_to.isoformat() if r.effective_to else None,
        }
        for r in rows
    ]


@router.post("/properties/{property_id}/legal-entity-mappings", status_code=status.HTTP_201_CREATED)
async def create_property_legal_entity(
    property_id: uuid.UUID,
    payload: PropertyLegalEntityCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("property.legal_entity.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_property_legal_entity(
            session, tenant_id=principal.tenant_id, property_id=property_id, payload=payload
        )
    except IntegrityError:
        raise _conflict("Duplicate mapping, a second active primary mapping, or unknown legal entity")
    return {"id": str(row.id), "legal_entity_id": str(row.legal_entity_id), "is_primary": row.is_primary}
