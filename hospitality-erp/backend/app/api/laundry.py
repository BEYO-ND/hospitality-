"""Laundry job endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.laundry import Job, LinenCondition, LinenType, Provider, ProviderPrice
from app.schemas.laundry import LaundryJobCreate, LaundryLineCreate, LinenConditionChange, LinenTypeCreate, ProviderPriceCreate
from app.services import laundry as service

router = APIRouter(prefix="/api/v1", tags=["laundry"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if isinstance(exc, IntegrityError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate or invalid reference")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


def _job(row: Job) -> dict:
    return {"id": str(row.id), "job_number": row.job_number, "status": row.status, "total_cost": str(row.total_cost)}


@router.get("/laundry/linen-types")
async def list_linen_types(
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(LinenType).order_by(LinenType.name))).scalars().all()
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "status": r.status}
        for r in rows
        if r.status == "active"
    ]


@router.post("/laundry/linen-types", status_code=status.HTTP_201_CREATED)
async def create_linen_type(
    payload: LinenTypeCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.linen_type.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = LinenType(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate linen type code")
    return {"id": str(row.id), "code": row.code, "name": row.name, "status": row.status}


@router.get("/laundry/providers")
async def list_providers(
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Provider).order_by(Provider.name))).scalars().all()
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "status": r.status}
        for r in rows
        if r.status == "active"
    ]


@router.get("/laundry/linen-conditions")
async def list_linen_conditions(
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(LinenCondition).order_by(LinenCondition.sort_order))
    ).scalars().all()
    return [
        {"code": r.code, "name": r.name, "is_terminal": r.is_terminal, "sort_order": r.sort_order}
        for r in rows
    ]


@router.get("/laundry-jobs")
async def list_jobs(
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(Job).order_by(Job.created_at.desc()).limit(100))
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "job_number": row.job_number,
            "status": row.status,
            "service_mode": row.service_mode,
            "total_cost": str(row.total_cost),
        }
        for row in rows
    ]


@router.post("/laundry-jobs", status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: LaundryJobCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        job = await service.create_job(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except service.LaundryError as exc:
        raise _error(exc)
    return _job(job)


@router.post("/laundry-jobs/{job_id}/lines", status_code=status.HTTP_201_CREATED)
async def add_line(
    job_id: uuid.UUID,
    payload: LaundryLineCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    job = await session.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    try:
        line = await service.add_job_line(session, job=job, **payload.model_dump())
    except service.LaundryError as exc:
        raise _error(exc)
    return {"id": str(line.id), "total_cost": str(line.total_cost)}


@router.post("/laundry-jobs/{job_id}/dispatch")
async def dispatch_job(
    job_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.dispatch"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        job = await service.dispatch_job(session, job_id=job_id, changed_by=principal.user_id)
    except (LookupError, service.LaundryError) as exc:
        raise _error(exc)
    return _job(job)


@router.post("/laundry-jobs/{job_id}/receive")
async def receive_job(
    job_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.receive"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        job = await service.receive_job(session, job_id=job_id, changed_by=principal.user_id)
    except (LookupError, service.LaundryError) as exc:
        raise _error(exc)
    return _job(job)


@router.post("/laundry-jobs/{job_id}/complete")
async def complete_job(
    job_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.job.complete"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        job = await service.complete_job(session, job_id=job_id, changed_by=principal.user_id)
    except (LookupError, service.LaundryError) as exc:
        raise _error(exc)
    return _job(job)


@router.post("/linen-batches/{linen_batch_id}/condition")
async def change_linen_condition(
    linen_batch_id: uuid.UUID,
    payload: LinenConditionChange,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.condition.change"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        log = await service.change_linen_condition(
            session,
            linen_batch_id=linen_batch_id,
            to_code=payload.to_code,
            changed_by=principal.user_id,
            quantity=payload.quantity,
            job_line_id=payload.job_line_id,
            reason=payload.reason,
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linen batch not found")
    except service.LaundryError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(log.id), "from_code": log.from_code, "to_code": log.to_code}


@router.get("/providers/{provider_id}/prices")
async def list_provider_prices(
    provider_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.provider_price.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(ProviderPrice).where(ProviderPrice.provider_id == provider_id).order_by(ProviderPrice.effective_from.desc())
        )
    ).scalars().all()
    return [
        {"id": str(r.id), "linen_type_id": str(r.linen_type_id), "unit_price": str(r.unit_price), "effective_from": r.effective_from.isoformat()}
        for r in rows
    ]


@router.post("/providers/{provider_id}/prices", status_code=status.HTTP_201_CREATED)
async def create_provider_price(
    provider_id: uuid.UUID,
    payload: ProviderPriceCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("laundry.provider_price.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = ProviderPrice(tenant_id=principal.tenant_id, provider_id=provider_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate price scope or invalid reference")
    return {"id": str(row.id), "unit_price": str(row.unit_price)}
