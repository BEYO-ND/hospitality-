"""Payroll endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.schemas.payroll import PayrollPost, PayrollRunCreate
from app.models.hr import PayrollRun
from app.services import payroll as service

router = APIRouter(prefix="/api/v1", tags=["payroll"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


@router.get("/payroll-runs")
async def list_runs(
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(PayrollRun).order_by(PayrollRun.period_start.desc()).limit(100))
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "run_number": row.run_number,
            "status": row.status,
            "total_net": str(row.total_net),
        }
        for row in rows
    ]


@router.post("/payroll-runs", status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: PayrollRunCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        run = await service.create_run(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except service.PayrollError as exc:
        raise _error(exc)
    return {"id": str(run.id), "run_number": run.run_number, "status": run.status}


@router.post("/payroll-runs/{run_id}/calculate")
async def calculate_run(
    run_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.calculate"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        run = await service.calculate_run(session, run_id=run_id)
    except (LookupError, service.PayrollError) as exc:
        raise _error(exc)
    return {
        "id": str(run.id),
        "status": run.status,
        "total_gross": str(run.total_gross),
        "total_deductions": str(run.total_deductions),
        "total_net": str(run.total_net),
    }


@router.post("/payroll-runs/{run_id}/approve")
async def approve_run(
    run_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.payroll.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        run = await service.approve_run(session, run_id=run_id, approver_id=principal.user_id)
    except (LookupError, service.PayrollError) as exc:
        raise _error(exc)
    return {"id": str(run.id), "status": run.status, "approval_id": str(run.approval_id)}


@router.post("/payroll-runs/{run_id}/post")
async def post_run(
    run_id: uuid.UUID,
    payload: PayrollPost,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.payroll.post"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        run = await service.post_run(
            session, run_id=run_id, posted_by=principal.user_id, journal_entry_id=payload.journal_entry_id
        )
    except (LookupError, service.PayrollError) as exc:
        raise _error(exc)
    return {"id": str(run.id), "status": run.status, "journal_entry_id": str(run.journal_entry_id)}
