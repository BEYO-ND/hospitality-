"""Procurement endpoints: request -> approval -> order -> receipt."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.procurement import PurchaseOrder, PurchaseRequest
from app.schemas.procurement import ApprovalDecision, OrderFromRequest, ReceiptCreate, RequestCreate
from app.services import procurement as service

router = APIRouter(prefix="/api/v1", tags=["procurement"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


@router.get("/purchase-requests")
async def list_purchase_requests(
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.request.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(PurchaseRequest).order_by(PurchaseRequest.request_number).limit(100))
    ).scalars().all()
    return [{"id": str(row.id), "request_number": row.request_number, "status": row.status} for row in rows]


@router.get("/purchase-orders")
async def list_purchase_orders(
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.order.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(PurchaseOrder).order_by(PurchaseOrder.order_number).limit(100))
    ).scalars().all()
    return [{"id": str(row.id), "order_number": row.order_number, "status": row.status} for row in rows]


@router.post("/purchase-requests", status_code=status.HTTP_201_CREATED)
async def create_request(
    payload: RequestCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.request.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        request = await service.create_request(
            session,
            tenant_id=principal.tenant_id,
            property_id=payload.property_id,
            department_id=payload.department_id,
            needed_by=payload.needed_by,
            requested_by=principal.user_id,
            lines=[line.model_dump() for line in payload.lines],
        )
    except IntegrityError:
        raise _error(IntegrityError("Invalid reference"))
    return {"id": str(request.id), "request_number": request.request_number, "status": request.status}


@router.post("/purchase-requests/{request_id}/submit")
async def submit_request(
    request_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.request.submit"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        request = await service.submit_request(session, request_id=request_id)
    except (LookupError, service.ProcurementError) as exc:
        raise _error(exc)
    return {"id": str(request.id), "status": request.status}


@router.post("/purchase-requests/{request_id}/approve")
async def approve_request(
    request_id: uuid.UUID,
    payload: ApprovalDecision,
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.request.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        request = await service.approve_request(
            session, request_id=request_id, approver_id=principal.user_id, decision=payload.decision
        )
    except (LookupError, service.ProcurementError) as exc:
        raise _error(exc)
    return {"id": str(request.id), "status": request.status}


@router.post("/purchase-requests/{request_id}/orders", status_code=status.HTTP_201_CREATED)
async def order_from_request(
    request_id: uuid.UUID,
    payload: OrderFromRequest,
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.order.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        order = await service.create_order_from_request(
            session,
            request_id=request_id,
            supplier_id=payload.supplier_id,
            legal_entity_id=payload.legal_entity_id,
            created_by=principal.user_id,
        )
    except (LookupError, service.ProcurementError) as exc:
        raise _error(exc)
    return {"id": str(order.id), "order_number": order.order_number, "status": order.status}


@router.post("/purchase-orders/{order_id}/issue")
async def issue_order(
    order_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.order.issue"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        order = await service.issue_order(session, order_id=order_id, issued_by=principal.user_id)
    except (LookupError, service.ProcurementError) as exc:
        raise _error(exc)
    return {"id": str(order.id), "status": order.status}


@router.post("/purchase-orders/{order_id}/receipts", status_code=status.HTTP_201_CREATED)
async def create_receipt(
    order_id: uuid.UUID,
    payload: ReceiptCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("procurement.receipt.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        receipt = await service.create_goods_receipt(
            session,
            order_id=order_id,
            warehouse_id=payload.warehouse_id,
            receipt_number=payload.receipt_number,
            posted_by=principal.user_id,
            lines=[line.model_dump() for line in payload.lines],
        )
    except (LookupError, service.ProcurementError, IntegrityError) as exc:
        raise _error(exc)
    return {"id": str(receipt.id), "receipt_number": receipt.receipt_number, "status": receipt.status}
