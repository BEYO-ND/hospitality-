"""HR leave and expense endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.schemas.hr import ExpenseReimburse, LeaveDecision
from app.services import hr as service

router = APIRouter(prefix="/api/v1", tags=["hr"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


@router.post("/leave-requests/{request_id}/submit")
async def submit_leave_request(
    request_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.leave.request"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.submit_leave_request(session, request_id=request_id)
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/leave-requests/{request_id}/approve")
async def approve_leave_request(
    request_id: uuid.UUID,
    payload: LeaveDecision,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.leave.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.approve_leave_request(
            session,
            request_id=request_id,
            approver_id=principal.user_id,
            decision=payload.decision,
            rejection_reason=payload.rejection_reason,
        )
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/employee-expenses/{expense_id}/submit")
async def submit_expense(
    expense_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.expense.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.submit_expense(session, expense_id=expense_id)
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/employee-expenses/{expense_id}/approve")
async def approve_expense(
    expense_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("hr.expense.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.approve_expense(session, expense_id=expense_id, approver_id=principal.user_id)
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/employee-expenses/{expense_id}/reimburse")
async def reimburse_expense(
    expense_id: uuid.UUID,
    payload: ExpenseReimburse,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.expense.pay"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.reimburse_expense(
            session,
            expense_id=expense_id,
            payment_id=payload.payment_id,
            journal_entry_id=payload.journal_entry_id,
        )
    except (LookupError, service.HrError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status, "payment_id": str(row.payment_id), "journal_entry_id": str(row.journal_entry_id)}
