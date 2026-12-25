"""Restaurant order and kitchen endpoints."""
import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.idempotency import IdempotentRoute
from app.models.restaurant import MenuItem, MenuItemPrice, Outlet, SalesOrder, WasteRecord
from app.schemas.restaurant import DiscountCreate, MenuItemCreate, OrderCreate, OrderLineCreate, PreparedUpdate, WasteCreate
from app.services import restaurant as service

router = APIRouter(prefix="/api/v1", tags=["restaurant"], route_class=IdempotentRoute)


def _order(row: SalesOrder) -> dict:
    return {
        "id": str(row.id),
        "order_number": row.order_number,
        "status_code": row.status_code,
        "total_amount": str(row.total_amount),
    }


@router.get("/outlets")
async def list_outlets(
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Outlet).order_by(Outlet.name))).scalars().all()
    return [
        {"id": str(r.id), "property_id": str(r.property_id), "code": r.code, "name": r.name}
        for r in rows
        if r.status == "active"
    ]


@router.get("/menu-items")
async def list_menu_items(
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(MenuItem).order_by(MenuItem.name))).scalars().all()
    return [
        {
            "id": str(r.id),
            "property_id": str(r.property_id),
            "outlet_id": str(r.outlet_id),
            "code": r.code,
            "name": r.name,
        }
        for r in rows
        if r.status == "active"
    ]


@router.post("/menu-items", status_code=status.HTTP_201_CREATED)
async def create_menu_item(
    payload: MenuItemCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.menu_item.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = MenuItem(
        tenant_id=principal.tenant_id,
        created_by=principal.user_id,
        **payload.model_dump(exclude={"price"}),
    )
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate menu item code")
    if payload.price is not None:
        session.add(
            MenuItemPrice(
                tenant_id=principal.tenant_id,
                property_id=payload.property_id,
                outlet_id=payload.outlet_id,
                menu_item_id=row.id,
                amount=payload.price,
                effective_from=date.today(),
                status="active",
            )
        )
        await session.flush()
    return {"id": str(row.id), "code": row.code}


@router.get("/orders")
async def list_orders(
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(SalesOrder).order_by(SalesOrder.ordered_at.desc()).limit(100))
    ).scalars().all()
    return [_order(row) for row in rows]


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: OrderCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_order(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid reference")
    return _order(row)


@router.post("/orders/{order_id}/lines", status_code=status.HTTP_201_CREATED)
async def add_order_line(
    order_id: uuid.UUID,
    payload: OrderLineCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    order = await session.get(SalesOrder, order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    try:
        line = await service.add_order_line(
            session,
            order=order,
            menu_item_id=payload.menu_item_id,
            quantity=payload.quantity,
            idempotency_key=payload.idempotency_key,
            description=payload.description,
        )
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate line idempotency key")
    return {"id": str(line.id), "line_no": line.line_no, "unit_price": str(line.unit_price), "tax_amount": str(line.tax_amount)}


@router.post("/orders/{order_id}/submit")
async def submit_order(
    order_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.submit"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        ticket = await service.submit_order(session, order_id=order_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"kitchen_ticket_id": str(ticket.id)}


@router.post("/orders/{order_id}/complete")
async def complete_order(
    order_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.complete"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        order = await service.complete_order(session, order_id=order_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return _order(order)


@router.post("/orders/{order_id}/cancel")
async def cancel_order(
    order_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.cancel"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        order = await service.cancel_order(session, order_id=order_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return _order(order)


@router.get("/kitchen-tickets")
async def list_kitchen_tickets(
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.kitchen.update"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    station: str | None = None,
    include_done: bool = False,
) -> list[dict]:
    """Kitchen Display board: open tickets, lines and their age."""
    return await service.list_kitchen_tickets(session, station=station, include_done=include_done)


@router.post("/kitchen-ticket-lines/{ticket_line_id}/prepared")
async def record_prepared(
    ticket_line_id: uuid.UUID,
    payload: PreparedUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.kitchen.update"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        line = await service.record_prepared(
            session, ticket_line_id=ticket_line_id, prepared_quantity=payload.prepared_quantity
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket line not found")
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(line.id), "prepared_quantity": str(line.prepared_quantity), "status": line.status}


@router.post("/orders/{order_id}/folio-charge", status_code=status.HTTP_201_CREATED)
async def charge_order_to_folio(
    order_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.charge_folio"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        request = await service.charge_order_to_folio(session, order_id=order_id, created_by=principal.user_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Order already charged to the folio")
    return {"id": str(request.id), "status": request.status, "amount": str(request.amount)}


@router.post("/orders/{order_id}/discounts", status_code=status.HTTP_201_CREATED)
async def apply_order_discount(
    order_id: uuid.UUID,
    payload: DiscountCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.order.discount"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.apply_order_discount(
            session, order_id=order_id, applied_by=principal.user_id, **payload.model_dump()
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "amount": str(row.amount)}


@router.get("/outlets/{outlet_id}/waste")
async def list_waste(
    outlet_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.waste.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(WasteRecord).where(WasteRecord.outlet_id == outlet_id).order_by(WasteRecord.occurred_at.desc())
        )
    ).scalars().all()
    return [
        {"id": str(r.id), "quantity": str(r.quantity), "cost_amount": str(r.cost_amount), "reason": r.reason}
        for r in rows
    ]


@router.post("/outlets/{outlet_id}/waste", status_code=status.HTTP_201_CREATED)
async def record_waste(
    outlet_id: uuid.UUID,
    payload: WasteCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("restaurant.waste.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.record_waste(
            session, outlet_id=outlet_id, created_by=principal.user_id, **payload.model_dump()
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outlet not found")
    except service.OrderError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "quantity": str(row.quantity)}
