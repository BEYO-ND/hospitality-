"""Restaurant order services (DB-06).

Prices and taxes are snapshotted on order lines. Completion emits the billable
restaurant.order.completed event through the outbox.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guests import Folio, FolioLine
from app.models.restaurant import (
    FolioChargeRequest,
    KitchenTicket,
    KitchenTicketLine,
    OrderDiscount,
    OrderLine,
    Outlet,
    SalesOrder,
    WasteRecord,
)
from app.services.modules import module_code_for
from app.services.outbox import emit_event


class OrderError(Exception):
    """Base class for restaurant order failures."""


class InvalidStatus(OrderError):
    pass


async def _current_price(session: AsyncSession, *, tenant_id: uuid.UUID, menu_item_id: uuid.UUID) -> Decimal | None:
    return (
        await session.execute(
            text(
                """
                SELECT amount FROM restaurant.menu_item_price
                WHERE tenant_id = :tenant_id AND menu_item_id = :item_id AND status = 'active'
                  AND effective_from <= CURRENT_DATE
                  AND (effective_to IS NULL OR effective_to >= CURRENT_DATE)
                ORDER BY (menu_id IS NULL), effective_from DESC
                LIMIT 1
                """
            ),
            {"tenant_id": tenant_id, "item_id": menu_item_id},
        )
    ).scalar_one_or_none()


async def _current_tax_rate(session: AsyncSession, *, tenant_id: uuid.UUID, tax_code_id: uuid.UUID | None) -> Decimal:
    if tax_code_id is None:
        return Decimal("0")
    rate = (
        await session.execute(
            text(
                """
                SELECT rate FROM finance.tax_rule
                WHERE tenant_id = :tenant_id AND tax_code_id = :tax_code_id AND status = 'active'
                  AND effective_from <= CURRENT_DATE
                  AND (effective_to IS NULL OR effective_to >= CURRENT_DATE)
                ORDER BY effective_from DESC, calculation_order
                LIMIT 1
                """
            ),
            {"tenant_id": tenant_id, "tax_code_id": tax_code_id},
        )
    ).scalar_one_or_none()
    return Decimal(rate) if rate is not None else Decimal("0")


async def create_order(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    outlet_id: uuid.UUID,
    order_type: str,
    customer_type: str,
    created_by: uuid.UUID,
    source: str = "pos",
    guest_profile_id: uuid.UUID | None = None,
    reservation_id: uuid.UUID | None = None,
    folio_id: uuid.UUID | None = None,
    order_number: str | None = None,
) -> SalesOrder:
    order = SalesOrder(
        tenant_id=tenant_id,
        property_id=property_id,
        outlet_id=outlet_id,
        order_number=order_number or f"ORD-{uuid.uuid4().hex[:8].upper()}",
        order_type=order_type,
        customer_type=customer_type,
        source=source,
        guest_profile_id=guest_profile_id,
        reservation_id=reservation_id,
        folio_id=folio_id,
        status_code="open",
        ordered_at=datetime.now(timezone.utc),
        created_by=created_by,
    )
    session.add(order)
    await session.flush()
    return order


async def add_order_line(
    session: AsyncSession,
    *,
    order: SalesOrder,
    menu_item_id: uuid.UUID,
    quantity: Decimal,
    idempotency_key: str,
    description: str | None = None,
) -> OrderLine:
    if order.status_code not in ("open",):
        raise InvalidStatus("Lines can only be added to an open order")
    if quantity <= 0:
        raise OrderError("Quantity must be positive")
    price = await _current_price(session, tenant_id=order.tenant_id, menu_item_id=menu_item_id)
    if price is None:
        raise OrderError("No active price for the menu item")
    tax_code_id = (
        await session.execute(text("SELECT tax_code_id FROM restaurant.menu_item WHERE id = :id"), {"id": menu_item_id})
    ).scalar_one_or_none()
    tax_rate = await _current_tax_rate(session, tenant_id=order.tenant_id, tax_code_id=tax_code_id)
    next_no = (
        await session.execute(
            select(func.coalesce(func.max(OrderLine.line_no), 0) + 1).where(OrderLine.sales_order_id == order.id)
        )
    ).scalar_one()
    net = price * quantity
    line = OrderLine(
        tenant_id=order.tenant_id,
        property_id=order.property_id,
        sales_order_id=order.id,
        idempotency_key=idempotency_key,
        line_no=next_no,
        menu_item_id=menu_item_id,
        description=description or f"Item {menu_item_id}",
        quantity=quantity,
        unit_price=price,
        tax_amount=(net * tax_rate).quantize(Decimal("0.0001")),
    )
    session.add(line)
    await session.flush()
    return line


async def submit_order(session: AsyncSession, *, order_id: uuid.UUID) -> KitchenTicket:
    order = await session.get(SalesOrder, order_id)
    if order is None:
        raise LookupError("Order not found")
    if order.status_code != "open":
        raise InvalidStatus("Only an open order can be submitted")
    lines = list(
        (await session.execute(select(OrderLine).where(OrderLine.sales_order_id == order.id))).scalars().all()
    )
    if not lines:
        raise OrderError("Order has no lines")
    order.status_code = "submitted"
    ticket = KitchenTicket(tenant_id=order.tenant_id, property_id=order.property_id, sales_order_id=order.id, station="main")
    session.add(ticket)
    await session.flush()
    for line in lines:
        session.add(
            KitchenTicketLine(
                tenant_id=order.tenant_id,
                property_id=order.property_id,
                kitchen_ticket_id=ticket.id,
                order_line_id=line.id,
                quantity=line.quantity,
            )
        )
    await session.flush()
    return ticket


async def record_prepared(session: AsyncSession, *, ticket_line_id: uuid.UUID, prepared_quantity: Decimal) -> KitchenTicketLine:
    line = await session.get(KitchenTicketLine, ticket_line_id)
    if line is None:
        raise LookupError("Kitchen ticket line not found")
    if prepared_quantity < 0 or prepared_quantity > line.quantity:
        raise OrderError("Prepared quantity must be between 0 and the ordered quantity")
    line.prepared_quantity = prepared_quantity
    line.status = "ready" if prepared_quantity == line.quantity else "preparing"
    await session.flush()

    ticket = await session.get(KitchenTicket, line.kitchen_ticket_id)
    pending = (
        await session.execute(
            text("SELECT count(*) FROM restaurant.kitchen_ticket_line WHERE kitchen_ticket_id = :id AND prepared_quantity < quantity"),
            {"id": ticket.id},
        )
    ).scalar_one()
    if pending == 0:
        ticket.status = "ready"
        order = await session.get(SalesOrder, ticket.sales_order_id)
        order.status_code = "ready"
    else:
        ticket.status = "in_progress"
        order = await session.get(SalesOrder, ticket.sales_order_id)
        order.status_code = "in_kitchen"
    await session.flush()
    return line


async def complete_order(session: AsyncSession, *, order_id: uuid.UUID) -> SalesOrder:
    order = await session.get(SalesOrder, order_id)
    if order is None:
        raise LookupError("Order not found")
    if order.status_code not in ("submitted", "in_kitchen", "ready"):
        raise InvalidStatus("Only a submitted, in-kitchen or ready order can be completed")
    totals = (
        await session.execute(
            text(
                """
                SELECT COALESCE(SUM(quantity * unit_price - discount_amount), 0),
                       COALESCE(SUM(tax_amount), 0)
                FROM restaurant.order_line WHERE sales_order_id = :id AND status = 'active'
                """
            ),
            {"id": order.id},
        )
    ).one()
    order.subtotal_amount = Decimal(totals[0]).quantize(Decimal("0.0001"))
    order.tax_amount = Decimal(totals[1]).quantize(Decimal("0.0001"))
    order.total_amount = (
        order.subtotal_amount - order.discount_amount + order.tax_amount + order.service_charge_amount
    ).quantize(Decimal("0.0001"))
    order.status_code = "completed"
    order.completed_at = datetime.now(timezone.utc)
    await session.flush()
    await emit_event(
        session,
        tenant_id=order.tenant_id,
        event_type="restaurant.order.completed",
        aggregate_type="sales_order",
        aggregate_id=order.id,
        property_id=order.property_id,
        payload={"order_id": str(order.id), "total": str(order.total_amount)},
    )
    return order


async def cancel_order(session: AsyncSession, *, order_id: uuid.UUID) -> SalesOrder:
    order = await session.get(SalesOrder, order_id)
    if order is None:
        raise LookupError("Order not found")
    if order.status_code in ("completed", "cancelled", "voided"):
        raise InvalidStatus("Order is already terminal")
    order.status_code = "cancelled"
    order.cancelled_at = datetime.now(timezone.utc)
    await session.flush()
    return order


async def charge_order_to_folio(
    session: AsyncSession, *, order_id: uuid.UUID, created_by: uuid.UUID
) -> FolioChargeRequest:
    """Post a completed/ready order to its authorized folio (BR-RES-04)."""
    order = await session.get(SalesOrder, order_id)
    if order is None:
        raise LookupError("Order not found")
    if order.folio_id is None or order.guest_profile_id is None:
        raise OrderError("Order has no folio or guest")
    if order.status_code not in ("ready", "completed"):
        raise OrderError("Only a ready or completed order can be charged")
    now = datetime.now(timezone.utc)
    authorization = (
        await session.execute(
            text(
                """
                SELECT max_amount FROM guests.folio_authorization
                WHERE tenant_id = :tenant_id AND folio_id = :folio_id
                  AND guest_profile_id = :guest_id AND module_code = :module_code
                  AND status = 'active' AND valid_from <= :now
                  AND (valid_to IS NULL OR valid_to >= :now)
                """
            ),
            {
                "tenant_id": order.tenant_id,
                "folio_id": order.folio_id,
                "guest_id": order.guest_profile_id,
                "now": now,
                "module_code": module_code_for("restaurant"),
            },
        )
    ).first()
    if authorization is None:
        raise OrderError("No active folio authorization for this guest and module")
    if authorization.max_amount is not None:
        charged = (
            await session.execute(
                text(
                    "SELECT COALESCE(SUM(amount), 0) FROM guests.folio_line "
                    "WHERE folio_id = :folio_id AND source_module = 'restaurant' AND status = 'active'"
                ),
                {"folio_id": order.folio_id},
            )
        ).scalar_one()
        if Decimal(charged) + order.total_amount > authorization.max_amount:
            raise OrderError("Authorized folio cap would be exceeded")

    folio = await session.get(Folio, order.folio_id)
    if folio is None or folio.status != "open":
        raise OrderError("Folio is not open")
    line = FolioLine(
        tenant_id=order.tenant_id,
        property_id=order.property_id,
        folio_id=folio.id,
        idempotency_key=f"restaurant:{order.id}",
        line_type="restaurant_charge",
        source_module="restaurant",
        source_id=order.id,
        description=f"Restaurant order {order.order_number}",
        quantity=Decimal("1.0000"),
        unit_amount=order.subtotal_amount - order.discount_amount,
        tax_rate=Decimal("0"),
        tax_amount=order.tax_amount,
        amount=order.total_amount,
        created_by=created_by,
    )
    session.add(line)
    await session.flush()
    request = FolioChargeRequest(
        tenant_id=order.tenant_id,
        property_id=order.property_id,
        sales_order_id=order.id,
        folio_id=folio.id,
        guest_profile_id=order.guest_profile_id,
        idempotency_key=f"restaurant:{order.id}",
        amount=order.total_amount,
        status="posted",
    )
    session.add(request)
    await session.flush()
    return request


async def apply_order_discount(
    session: AsyncSession,
    *,
    order_id: uuid.UUID,
    code: str,
    discount_type: str,
    amount: Decimal,
    applied_by: uuid.UUID,
    order_line_id: uuid.UUID | None = None,
) -> OrderDiscount:
    order = await session.get(SalesOrder, order_id)
    if order is None:
        raise LookupError("Order not found")
    if order.status_code in ("completed", "cancelled", "voided"):
        raise OrderError("Order is terminal")
    if amount <= 0:
        raise OrderError("Discount amount must be positive")
    row = OrderDiscount(
        tenant_id=order.tenant_id,
        property_id=order.property_id,
        sales_order_id=order.id,
        order_line_id=order_line_id,
        applied_by=applied_by,
        code=code,
        discount_type=discount_type,
        amount=amount,
    )
    session.add(row)
    order.discount_amount += amount
    await session.flush()
    return row


async def record_waste(
    session: AsyncSession,
    *,
    outlet_id: uuid.UUID,
    quantity: Decimal,
    cost_amount: Decimal,
    reason: str,
    created_by: uuid.UUID,
    inventory_item_id: uuid.UUID | None = None,
    menu_item_id: uuid.UUID | None = None,
    uom_id: uuid.UUID | None = None,
) -> WasteRecord:
    outlet = await session.get(Outlet, outlet_id)
    if outlet is None:
        raise LookupError("Outlet not found")
    if quantity <= 0 or cost_amount < 0:
        raise OrderError("Quantity must be positive and cost non-negative")
    row = WasteRecord(
        tenant_id=outlet.tenant_id,
        property_id=outlet.property_id,
        outlet_id=outlet.id,
        inventory_item_id=inventory_item_id,
        menu_item_id=menu_item_id,
        uom_id=uom_id,
        quantity=quantity,
        cost_amount=cost_amount,
        reason=reason,
        occurred_at=datetime.now(timezone.utc),
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_kitchen_tickets(
    session: AsyncSession, *, station: str | None = None, include_done: bool = False
) -> list[dict]:
    """Kitchen Display data: open tickets with their lines and age."""
    query = (
        select(KitchenTicket, SalesOrder)
        .join(SalesOrder, SalesOrder.id == KitchenTicket.sales_order_id)
        .order_by(KitchenTicket.created_at)
    )
    if not include_done:
        query = query.where(KitchenTicket.status.in_(("pending", "in_progress", "ready")))
    if station:
        query = query.where(KitchenTicket.station == station)
    tickets = (await session.execute(query)).all()
    if not tickets:
        return []

    ticket_ids = [ticket.id for ticket, _ in tickets]
    lines = (
        await session.execute(
            select(KitchenTicketLine, OrderLine)
            .join(OrderLine, OrderLine.id == KitchenTicketLine.order_line_id)
            .where(KitchenTicketLine.kitchen_ticket_id.in_(ticket_ids))
            .order_by(KitchenTicketLine.created_at)
        )
    ).all()
    by_ticket: dict[uuid.UUID, list[dict]] = {}
    for line, order_line in lines:
        by_ticket.setdefault(line.kitchen_ticket_id, []).append(
            {
                "id": str(line.id),
                "description": order_line.description,
                "quantity": str(line.quantity),
                "prepared_quantity": str(line.prepared_quantity),
                "status": line.status,
            }
        )

    now = datetime.now(timezone.utc)
    return [
        {
            "id": str(ticket.id),
            "order_number": order.order_number,
            "station": ticket.station,
            "status": ticket.status,
            "created_at": ticket.created_at.isoformat(),
            "age_seconds": int((now - ticket.created_at).total_seconds()),
            "lines": by_ticket.get(ticket.id, []),
        }
        for ticket, order in tickets
    ]
