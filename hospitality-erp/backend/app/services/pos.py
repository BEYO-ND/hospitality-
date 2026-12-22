"""Point of Sale service layer: shifts, sales, payments, voids and refunds.

All functions run inside a caller-owned tenant session (RLS context) and never
commit; the session context manager does that. Money is kept as Decimal with
four fraction digits, matching the database columns.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guests import Folio
from app.models.identity import Permission, Role, RolePermission
from app.models.inventory import Item
from app.models.pos import (
    HeldSale,
    PosCashMovement,
    PosPayment,
    PosReceipt,
    PosRefund,
    PosRefundLine,
    PosSale,
    PosSaleLine,
    PosShift,
    PosTerminal,
)
from app.permissions import POS_ROLE_TEMPLATES
from app.services.audit import record_audit
from app.services.guests import post_pos_charge
from app.services.inventory import post_movement
from app.services.modules import module_code_for
from app.settings import get_settings

MONEY = Decimal("0.0001")


class PosError(Exception):
    """A POS business rule was violated."""


def _money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(MONEY)


async def _locked_sale(session: AsyncSession, sale_id: uuid.UUID) -> PosSale:
    sale = (
        await session.execute(select(PosSale).where(PosSale.id == sale_id).with_for_update())
    ).scalars().first()
    if sale is None:
        raise LookupError("Sale not found")
    return sale


async def _paid_amount(session: AsyncSession, sale_id: uuid.UUID) -> Decimal:
    return _money(
        (
            await session.execute(
                select(func.coalesce(func.sum(PosPayment.amount), 0)).where(
                    PosPayment.sale_id == sale_id, PosPayment.status == "captured"
                )
            )
        ).scalar_one()
    )


async def _recalculate(session: AsyncSession, sale: PosSale) -> None:
    totals = (
        await session.execute(
            select(
                func.coalesce(func.sum(PosSaleLine.line_total), 0),
                func.coalesce(func.sum(PosSaleLine.tax_amount), 0),
            ).where(PosSaleLine.sale_id == sale.id, PosSaleLine.status == "active")
        )
    ).one()
    gross = _money(totals[0])
    sale.tax_amount = _money(totals[1])
    # Subtotal is always net of tax; the total is what the guest pays.
    sale.subtotal_amount = _money(gross - sale.tax_amount)
    sale.total_amount = _money(gross - sale.discount_amount + sale.service_charge_amount + sale.tip_amount)
    await session.flush()


async def create_terminal(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    code: str,
    name: str,
    created_by: uuid.UUID,
    outlet_id: uuid.UUID | None = None,
    location_note: str | None = None,
    device_key: str | None = None,
    inventory_warehouse_id: uuid.UUID | None = None,
) -> PosTerminal:
    """Register a till/tablet for a property."""
    terminal = PosTerminal(
        tenant_id=tenant_id,
        property_id=property_id,
        outlet_id=outlet_id,
        code=code,
        name=name,
        location_note=location_note,
        device_key=device_key,
        inventory_warehouse_id=inventory_warehouse_id,
        created_by=created_by,
    )
    session.add(terminal)
    await session.flush()
    return terminal


async def open_shift(
    session: AsyncSession, *, terminal_id: uuid.UUID, opened_by: uuid.UUID, opening_float=0
) -> PosShift:
    """Open a cash drawer for a terminal (one open shift per terminal)."""
    terminal = await session.get(PosTerminal, terminal_id)
    if terminal is None or terminal.status != "active":
        raise PosError("Terminal is not active")
    existing = (
        await session.execute(select(PosShift.id).where(PosShift.terminal_id == terminal_id, PosShift.status == "open"))
    ).first()
    if existing is not None:
        raise PosError("This terminal already has an open shift")
    shift = PosShift(
        tenant_id=terminal.tenant_id,
        terminal_id=terminal_id,
        opened_by=opened_by,
        created_by=opened_by,
        opening_float=_money(opening_float),
    )
    session.add(shift)
    await session.flush()
    return shift


async def close_shift(
    session: AsyncSession, *, shift_id: uuid.UUID, closed_by: uuid.UUID, counted_cash
) -> PosShift:
    """Close the drawer, computing expected cash from payments and cash movements."""
    shift = (
        await session.execute(select(PosShift).where(PosShift.id == shift_id).with_for_update())
    ).scalars().first()
    if shift is None:
        raise LookupError("Shift not found")
    if shift.status != "open":
        raise PosError("Shift is already closed")
    shift.expected_cash = await _expected_cash(session, shift)
    shift.counted_cash = _money(counted_cash)
    shift.cash_variance = _money(shift.counted_cash - shift.expected_cash)
    shift.status = "closed"
    shift.closed_by = closed_by
    shift.closed_at = datetime.now(timezone.utc)
    await session.flush()
    return shift


async def _cash_totals(session: AsyncSession, shift_id: uuid.UUID) -> tuple[Decimal, Decimal, Decimal]:
    """(cash payments, cash in, cash out) for one shift."""
    cash_taken = (
        await session.execute(
            select(func.coalesce(func.sum(PosPayment.amount), 0))
            .join(PosSale, PosSale.id == PosPayment.sale_id)
            .where(PosSale.shift_id == shift_id, PosPayment.method == "cash", PosPayment.status == "captured")
        )
    ).scalar_one()
    movements = (
        await session.execute(select(PosCashMovement).where(PosCashMovement.shift_id == shift_id))
    ).scalars().all()
    cash_in = sum((row.amount for row in movements if row.movement_type == "in"), Decimal("0"))
    cash_out = sum((row.amount for row in movements if row.movement_type != "in"), Decimal("0"))
    return _money(cash_taken), _money(cash_in), _money(cash_out)


async def _expected_cash(session: AsyncSession, shift: PosShift) -> Decimal:
    payments, cash_in, cash_out = await _cash_totals(session, shift.id)
    return _money(shift.opening_float + payments + cash_in - cash_out)


async def _issue_sold_stock(session: AsyncSession, *, sale: PosSale, created_by: uuid.UUID) -> None:
    """Deduct stock through the inventory ledger (never by direct writes)."""
    terminal = await session.get(PosTerminal, sale.terminal_id)
    if terminal is None or terminal.inventory_warehouse_id is None:
        return
    lines = (
        await session.execute(
            select(PosSaleLine).where(PosSaleLine.sale_id == sale.id, PosSaleLine.status == "active")
        )
    ).scalars().all()
    for line in lines:
        if line.inventory_item_id is None:
            continue
        item = await session.get(Item, line.inventory_item_id)
        if item is None:
            continue
        await post_movement(
            session,
            tenant_id=sale.tenant_id,
            property_id=sale.property_id,
            item_id=item.id,
            warehouse_id=terminal.inventory_warehouse_id,
            uom_id=item.base_uom_id,
            movement_type="issue",
            quantity=line.quantity,
            source_module="pos",
            idempotency_key=f"pos:{sale.id}:{line.id}",
            created_by=created_by,
        )


async def _reverse_refunded_stock(session: AsyncSession, *, refund: PosRefund, created_by: uuid.UUID) -> None:
    """Return stock for a full refund, again only through the ledger."""
    sale = await session.get(PosSale, refund.sale_id)
    if sale is None or _money(refund.amount) < _money(sale.total_amount):
        return
    terminal = await session.get(PosTerminal, sale.terminal_id)
    if terminal is None or terminal.inventory_warehouse_id is None:
        return
    lines = (
        await session.execute(
            select(PosSaleLine).where(PosSaleLine.sale_id == sale.id, PosSaleLine.status == "active")
        )
    ).scalars().all()
    for line in lines:
        if line.inventory_item_id is None:
            continue
        item = await session.get(Item, line.inventory_item_id)
        if item is None:
            continue
        await post_movement(
            session,
            tenant_id=sale.tenant_id,
            property_id=sale.property_id,
            item_id=item.id,
            warehouse_id=terminal.inventory_warehouse_id,
            uom_id=item.base_uom_id,
            movement_type="receipt",
            quantity=line.quantity,
            source_module="pos",
            idempotency_key=f"pos-refund:{refund.id}:{line.id}",
            created_by=created_by,
        )


async def record_cash_movement(
    session: AsyncSession,
    *,
    shift_id: uuid.UUID,
    movement_type: str,
    amount,
    reason: str,
    created_by: uuid.UUID,
) -> PosCashMovement:
    """Record cash entering or leaving the drawer during an open shift."""
    shift = (
        await session.execute(select(PosShift).where(PosShift.id == shift_id).with_for_update())
    ).scalars().first()
    if shift is None:
        raise LookupError("Shift not found")
    if shift.status != "open":
        raise PosError("Cash movements require an open shift")
    if movement_type not in ("in", "out", "drop", "payout"):
        raise PosError("Unknown cash movement type")
    value = _money(amount)
    if value <= 0:
        raise PosError("Cash movement must be positive")
    row = PosCashMovement(
        tenant_id=shift.tenant_id,
        shift_id=shift_id,
        movement_type=movement_type,
        amount=value,
        reason=reason,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def shift_summary(session: AsyncSession, shift_id: uuid.UUID) -> dict:
    """Drawer reconciliation: float, payments, movements, expected and counted cash."""
    shift = await session.get(PosShift, shift_id)
    if shift is None:
        raise LookupError("Shift not found")
    payments, cash_in, cash_out = await _cash_totals(session, shift_id)
    movements = (
        await session.execute(
            select(PosCashMovement).where(PosCashMovement.shift_id == shift_id).order_by(PosCashMovement.created_at)
        )
    ).scalars().all()
    return {
        "shift_id": str(shift.id),
        "status": shift.status,
        "opening_float": str(shift.opening_float),
        "cash_payments": str(payments),
        "cash_in": str(cash_in),
        "cash_out": str(cash_out),
        "expected_cash": str(_money(shift.opening_float + payments + cash_in - cash_out)),
        "counted_cash": str(shift.counted_cash) if shift.counted_cash is not None else None,
        "cash_variance": str(shift.cash_variance) if shift.cash_variance is not None else None,
        "movements": [
            {
                "id": str(row.id),
                "movement_type": row.movement_type,
                "amount": str(row.amount),
                "reason": row.reason,
                "created_at": row.created_at.isoformat(),
            }
            for row in movements
        ],
    }


async def open_sale(
    session: AsyncSession,
    *,
    terminal_id: uuid.UUID,
    shift_id: uuid.UUID,
    property_id: uuid.UUID,
    created_by: uuid.UUID,
    sale_type: str = "walk_in",
    guest_folio_id: uuid.UUID | None = None,
    reservation_id: uuid.UUID | None = None,
    sale_number: str | None = None,
    tax_inclusive: bool = False,
) -> PosSale:
    """Start a held ticket on an open shift."""
    shift = await session.get(PosShift, shift_id)
    if shift is None or shift.status != "open":
        raise PosError("No open shift for this sale")
    if shift.terminal_id != terminal_id:
        raise PosError("Shift belongs to another terminal")
    sale = PosSale(
        tenant_id=shift.tenant_id,
        property_id=property_id,
        terminal_id=terminal_id,
        shift_id=shift_id,
        sale_number=sale_number or f"S-{uuid.uuid4().hex[:10].upper()}",
        sale_type=sale_type,
        status="held",
        held_at=datetime.now(timezone.utc),
        guest_folio_id=guest_folio_id,
        reservation_id=reservation_id,
        tax_inclusive=tax_inclusive,
        created_by=created_by,
    )
    session.add(sale)
    await session.flush()
    return sale


async def add_line(
    session: AsyncSession,
    *,
    sale_id: uuid.UUID,
    description: str,
    quantity,
    unit_price,
    idempotency_key: str,
    menu_item_id: uuid.UUID | None = None,
    inventory_item_id: uuid.UUID | None = None,
    discount_amount=0,
    tax_amount=0,
) -> PosSaleLine:
    """Add one item; the same idempotency key returns the existing line."""
    sale = await _locked_sale(session, sale_id)
    if sale.status != "held":
        raise PosError("Lines can only be added to an open sale")
    existing = (
        await session.execute(
            select(PosSaleLine).where(
                PosSaleLine.sale_id == sale_id, PosSaleLine.idempotency_key == idempotency_key
            )
        )
    ).scalars().first()
    if existing is not None:
        return existing

    qty = _money(quantity)
    if qty <= 0:
        raise PosError("Quantity must be positive")
    price = _money(unit_price)
    # Inclusive pricing: the tax is already part of the price. Exclusive:
    # the tax is added on top.
    line_total = _money(qty * price - _money(discount_amount))
    if not sale.tax_inclusive:
        line_total = _money(line_total + _money(tax_amount))
    if line_total < 0:
        raise PosError("Line total cannot be negative")
    line_no = (
        await session.execute(
            select(func.coalesce(func.max(PosSaleLine.line_no), 0) + 1).where(PosSaleLine.sale_id == sale_id)
        )
    ).scalar_one()
    line = PosSaleLine(
        tenant_id=sale.tenant_id,
        sale_id=sale_id,
        line_no=line_no,
        idempotency_key=idempotency_key,
        menu_item_id=menu_item_id,
        inventory_item_id=inventory_item_id,
        description=description,
        quantity=qty,
        unit_price=price,
        discount_amount=_money(discount_amount),
        tax_amount=_money(tax_amount),
        line_total=line_total,
    )
    session.add(line)
    await session.flush()
    await _recalculate(session, sale)
    return line


async def apply_discount(
    session: AsyncSession, *, sale_id: uuid.UUID, discount_amount, created_by: uuid.UUID
) -> PosSale:
    """Set the ticket-level discount (never more than the subtotal)."""
    sale = await _locked_sale(session, sale_id)
    if sale.status != "held":
        raise PosError("Discounts only apply to an open sale")
    discount = _money(discount_amount)
    if discount < 0 or discount > sale.subtotal_amount:
        raise PosError("Discount must be between 0 and the subtotal")
    sale.discount_amount = discount
    await _recalculate(session, sale)
    await record_audit(
        session,
        tenant_id=sale.tenant_id,
        action_code="pos.sale.discount",
        actor_id=created_by,
        resource_type="pos_sale",
        resource_id=sale.id,
        details={"discount_amount": str(discount), "subtotal": str(sale.subtotal_amount)},
    )
    return sale


async def apply_adjustments(
    session: AsyncSession,
    *,
    sale_id: uuid.UUID,
    tip_amount=None,
    service_charge_amount=None,
    tip_distribution: str | None = None,
    service_charge_distribution: str | None = None,
) -> PosSale:
    """Set tips/service charge (and their distribution) on an open sale."""
    sale = await _locked_sale(session, sale_id)
    if sale.status != "held":
        raise PosError("Adjustments only apply to an open sale")
    settings = get_settings()
    if tip_amount is not None:
        tip = _money(tip_amount)
        if tip < 0:
            raise PosError("Tip cannot be negative")
        sale.tip_amount = tip
    if service_charge_amount is not None:
        charge = _money(service_charge_amount)
        if charge < 0:
            raise PosError("Service charge cannot be negative")
        sale.service_charge_amount = charge
    sale.tip_distribution = tip_distribution or settings.pos_tip_distribution
    sale.service_charge_distribution = service_charge_distribution or settings.pos_service_charge_distribution
    await _recalculate(session, sale)
    return sale


async def take_payment(
    session: AsyncSession,
    *,
    sale_id: uuid.UUID,
    method: str,
    amount,
    idempotency_key: str,
    created_by: uuid.UUID,
    paid_at: datetime | None = None,
    reference: str | None = None,
) -> PosPayment:
    """Capture a (possibly split) payment; completes the sale when fully paid."""
    sale = await _locked_sale(session, sale_id)
    if sale.status != "held":
        raise PosError("This sale cannot take payments")
    existing = (
        await session.execute(
            select(PosPayment).where(
                PosPayment.sale_id == sale_id, PosPayment.idempotency_key == idempotency_key
            )
        )
    ).scalars().first()
    if existing is not None:
        return existing

    value = _money(amount)
    if value <= 0:
        raise PosError("Payment must be positive")
    paid = await _paid_amount(session, sale_id)
    outstanding = _money(sale.total_amount - paid)
    if value > outstanding:
        raise PosError("Payment exceeds the outstanding amount")

    payment_seq = (
        await session.execute(
            select(func.coalesce(func.max(PosPayment.payment_seq), 0) + 1).where(PosPayment.sale_id == sale_id)
        )
    ).scalar_one()
    payment = PosPayment(
        tenant_id=sale.tenant_id,
        sale_id=sale_id,
        payment_seq=payment_seq,
        method=method,
        amount=value,
        reference=reference,
        idempotency_key=idempotency_key,
        paid_at=paid_at or datetime.now(timezone.utc),
        created_by=created_by,
    )
    session.add(payment)
    await session.flush()

    if method == "room_charge":
        # A room charge must land on the guest's folio, not just the POS ledger.
        if sale.guest_folio_id is None:
            raise PosError("Room charge requires a guest folio on the sale")
        folio = await session.get(Folio, sale.guest_folio_id)
        if folio is None or folio.status != "open":
            raise PosError("Guest folio is not open")
        await post_pos_charge(
            session,
            folio=folio,
            sale_id=sale.id,
            amount=value,
            description=f"POS {sale.sale_number}",
            idempotency_key=f"pos:{payment.id}",
            created_by=created_by,
        )

    if _money(paid + value) >= sale.total_amount:
        sale.status = "completed"
        sale.completed_at = datetime.now(timezone.utc)
        held = (
            await session.execute(select(HeldSale).where(HeldSale.sale_id == sale.id))
        ).scalars().first()
        if held is not None and held.resumed_at is None:
            held.resumed_at = datetime.now(timezone.utc)
        await _issue_sold_stock(session, sale=sale, created_by=created_by)
        # One receipt per completed sale, created with the sale.
        receipt = (
            await session.execute(select(PosReceipt).where(PosReceipt.sale_id == sale.id))
        ).scalars().first()
        if receipt is None:
            session.add(
                PosReceipt(
                    tenant_id=sale.tenant_id,
                    sale_id=sale.id,
                    receipt_number=f"R-{sale.sale_number}",
                    issued_at=datetime.now(timezone.utc),
                )
            )
        await session.flush()
    return payment


async def void_sale(
    session: AsyncSession, *, sale_id: uuid.UUID, voided_by: uuid.UUID, reason: str | None = None
) -> PosSale:
    """Void an unpaid sale (refund the payments first otherwise)."""
    sale = await _locked_sale(session, sale_id)
    if sale.status in ("voided", "refunded"):
        raise PosError("Sale is already voided")
    if await _paid_amount(session, sale_id) > 0:
        raise PosError("Refund the payments before voiding the sale")
    sale.status = "voided"
    sale.voided_at = datetime.now(timezone.utc)
    await session.execute(
        update(PosSaleLine).where(PosSaleLine.sale_id == sale_id, PosSaleLine.status == "active").values(status="voided")
    )
    await session.flush()
    await record_audit(
        session,
        tenant_id=sale.tenant_id,
        action_code="pos.sale.voided",
        actor_id=voided_by,
        resource_type="pos_sale",
        resource_id=sale.id,
        details={"reason": reason} if reason else None,
    )
    return sale


async def create_refund(
    session: AsyncSession,
    *,
    sale_id: uuid.UUID,
    reason: str,
    created_by: uuid.UUID,
    amount=None,
    payment_id: uuid.UUID | None = None,
    receipt_id: uuid.UUID | None = None,
    lines: list[dict] | None = None,
) -> PosRefund:
    """Request a refund against a completed sale (manager approval follows).

    ``lines`` ([{sale_line_id, quantity}]) ties the refund to what was sold: a
    line can never be refunded beyond its sold quantity. ``receipt_id`` points
    at the original receipt.
    """
    sale = await _locked_sale(session, sale_id)
    if sale.status not in ("completed", "refunded"):
        raise PosError("Only a completed sale can be refunded")

    if receipt_id is not None:
        receipt = await session.get(PosReceipt, receipt_id)
        if receipt is None or receipt.sale_id != sale_id:
            raise PosError("Receipt does not belong to this sale")

    line_amounts: list[tuple[PosSaleLine, Decimal, Decimal]] = []
    for entry in lines or []:
        line = await session.get(PosSaleLine, entry["sale_line_id"])
        if line is None or line.sale_id != sale_id:
            raise PosError("Line does not belong to this sale")
        quantity = _money(entry["quantity"])
        if quantity <= 0:
            raise PosError("Refund quantity must be positive")
        already = _money(
            (
                await session.execute(
                    select(func.coalesce(func.sum(PosRefundLine.quantity), 0))
                    .join(PosRefund, PosRefund.id == PosRefundLine.refund_id)
                    .where(
                        PosRefundLine.sale_line_id == line.id,
                        PosRefund.status.in_(("pending", "approved", "processed")),
                    )
                )
            ).scalar_one()
        )
        if quantity > _money(line.quantity) - already:
            raise PosError("Refund exceeds the sold quantity for a line")
        line_amounts.append((line, quantity, _money(line.unit_price * quantity)))

    selected_total = _money(sum((item[2] for item in line_amounts), Decimal("0")))
    value = _money(amount) if amount is not None else selected_total
    if value <= 0:
        raise PosError("Refund must be positive")
    if line_amounts and value > selected_total:
        raise PosError("Refund exceeds the selected lines")

    paid = await _paid_amount(session, sale_id)
    pending = _money(
        (
            await session.execute(
                select(func.coalesce(func.sum(PosRefund.amount), 0)).where(
                    PosRefund.sale_id == sale_id, PosRefund.status.in_(("pending", "approved", "processed"))
                )
            )
        ).scalar_one()
    )
    if value > paid - pending:
        raise PosError("Refund exceeds the refundable amount")
    refund = PosRefund(
        tenant_id=sale.tenant_id,
        sale_id=sale_id,
        payment_id=payment_id,
        receipt_id=receipt_id,
        reason=reason,
        amount=value,
        created_by=created_by,
    )
    session.add(refund)
    await session.flush()
    for line, quantity, line_value in line_amounts:
        session.add(
            PosRefundLine(
                tenant_id=sale.tenant_id,
                refund_id=refund.id,
                sale_line_id=line.id,
                quantity=quantity,
                amount=line_value,
            )
        )
    await session.flush()
    await record_audit(
        session,
        tenant_id=sale.tenant_id,
        action_code="pos.refund.requested",
        actor_id=created_by,
        resource_type="pos_refund",
        resource_id=refund.id,
        details={
            "amount": str(value),
            "sale_id": str(sale.id),
            "reason": reason[:500],
            "receipt_id": str(receipt_id) if receipt_id else None,
        },
    )
    return refund


async def list_refunds(session: AsyncSession, *, status_value: str | None = None) -> list[dict]:
    query = select(PosRefund, PosSale).join(PosSale, PosSale.id == PosRefund.sale_id).order_by(PosRefund.created_at.desc())
    if status_value is not None:
        query = query.where(PosRefund.status == status_value)
    return [
        {
            "id": str(refund.id),
            "sale_id": str(refund.sale_id),
            "sale_number": sale.sale_number,
            "amount": str(refund.amount),
            "status": refund.status,
            "reason": refund.reason,
            "receipt_id": str(refund.receipt_id) if refund.receipt_id else None,
            "created_at": refund.created_at.isoformat(),
        }
        for refund, sale in (await session.execute(query)).all()
    ]


async def decide_refund(
    session: AsyncSession, *, refund_id: uuid.UUID, approved_by: uuid.UUID, approve: bool
) -> PosRefund:
    """Approve (and process) or reject a pending refund."""
    refund = (
        await session.execute(select(PosRefund).where(PosRefund.id == refund_id).with_for_update())
    ).scalars().first()
    if refund is None:
        raise LookupError("Refund not found")
    if refund.status != "pending":
        raise PosError("Refund was already decided")
    if refund.created_by == approved_by:
        # Separation of duties: the requester cannot approve their own refund.
        raise PosError("A refund must be approved by a different user")
    refund.approved_by = approved_by
    if approve:
        refund.status = "processed"
        refund.processed_at = datetime.now(timezone.utc)
        await _reverse_refunded_stock(session, refund=refund, created_by=approved_by)
    else:
        refund.status = "rejected"
    await session.flush()
    await record_audit(
        session,
        tenant_id=refund.tenant_id,
        action_code="pos.refund.approved" if approve else "pos.refund.rejected",
        actor_id=approved_by,
        resource_type="pos_refund",
        resource_id=refund.id,
        details={"amount": str(refund.amount), "sale_id": str(refund.sale_id)},
    )
    return refund


async def shift_report(session: AsyncSession, shift_id: uuid.UUID, *, kind: str = "x") -> dict:
    """X (interim) or Z (end-of-shift) report: sales, tax, payment mix, cash variance."""
    kind = kind.lower()
    if kind not in ("x", "z"):
        raise PosError("Report kind must be x or z")
    shift = await session.get(PosShift, shift_id)
    if shift is None:
        raise LookupError("Shift not found")
    if kind == "z" and shift.status != "closed":
        raise PosError("The Z report requires a closed shift")
    terminal = await session.get(PosTerminal, shift.terminal_id)

    sales = (
        await session.execute(
            select(
                func.count(PosSale.id),
                func.coalesce(func.sum(PosSale.subtotal_amount), 0),
                func.coalesce(func.sum(PosSale.discount_amount), 0),
                func.coalesce(func.sum(PosSale.tax_amount), 0),
                func.coalesce(func.sum(PosSale.service_charge_amount), 0),
                func.coalesce(func.sum(PosSale.tip_amount), 0),
                func.coalesce(func.sum(PosSale.total_amount), 0),
            ).where(PosSale.shift_id == shift_id, PosSale.status.in_(("completed", "refunded")))
        )
    ).one()
    payment_rows = (
        await session.execute(
            select(PosPayment.method, func.coalesce(func.sum(PosPayment.amount), 0), func.count())
            .join(PosSale, PosSale.id == PosPayment.sale_id)
            .where(PosSale.shift_id == shift_id, PosPayment.status == "captured")
            .group_by(PosPayment.method)
        )
    ).all()
    refunds = (
        await session.execute(
            select(func.coalesce(func.sum(PosRefund.amount), 0), func.count())
            .join(PosSale, PosSale.id == PosRefund.sale_id)
            .where(PosSale.shift_id == shift_id, PosRefund.status == "processed")
        )
    ).one()
    summary = await shift_summary(session, shift_id)
    payments = {method: {"amount": str(_money(amount)), "count": count} for method, amount, count in payment_rows}
    return {
        "kind": kind.upper(),
        "shift_id": str(shift.id),
        "terminal_code": terminal.code if terminal else None,
        "status": shift.status,
        "opened_at": shift.opened_at.isoformat(),
        "closed_at": shift.closed_at.isoformat() if shift.closed_at else None,
        "sales_count": sales[0],
        "gross_sales": str(_money(sales[1])),
        "discounts": str(_money(sales[2])),
        "tax": str(_money(sales[3])),
        "service_charge": str(_money(sales[4])),
        "tips": str(_money(sales[5])),
        "net_sales": str(_money(sales[6])),
        "payments": payments,
        "payment_total": str(_money(sum(Decimal(item["amount"]) for item in payments.values()))),
        "refunds_amount": str(_money(refunds[0])),
        "refunds_count": refunds[1],
        "opening_float": summary["opening_float"],
        "cash_payments": summary["cash_payments"],
        "cash_in": summary["cash_in"],
        "cash_out": summary["cash_out"],
        "expected_cash": summary["expected_cash"],
        "counted_cash": summary["counted_cash"],
        "cash_variance": summary["cash_variance"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


async def ensure_standard_roles(session: AsyncSession, *, tenant_id: uuid.UUID, actor_id: uuid.UUID) -> list[dict]:
    """Create/refresh the cashier, supervisor and manager roles (idempotent)."""
    results = []
    for code, permission_codes in POS_ROLE_TEMPLATES.items():
        role = (
            await session.execute(select(Role).where(Role.tenant_id == tenant_id, Role.code == code))
        ).scalars().first()
        if role is None:
            role = Role(
                tenant_id=tenant_id,
                code=code,
                name=code.replace("-", " ").title(),
                created_by=actor_id,
            )
            session.add(role)
            await session.flush()
        granted = set(
            (
                await session.execute(
                    select(Permission.code)
                    .join(RolePermission, RolePermission.permission_id == Permission.id)
                    .where(RolePermission.role_id == role.id)
                )
            ).scalars().all()
        )
        for permission_code in permission_codes:
            if permission_code in granted:
                continue
            permission = (
                await session.execute(select(Permission).where(Permission.code == permission_code))
            ).scalars().first()
            if permission is None:
                permission = Permission(code=permission_code, module_code=module_code_for(permission_code))
                session.add(permission)
                await session.flush()
            session.add(
                RolePermission(
                    tenant_id=tenant_id,
                    role_id=role.id,
                    permission_id=permission.id,
                    created_by=actor_id,
                )
            )
        results.append({"id": str(role.id), "code": role.code, "permissions": permission_codes})
    await session.flush()
    return results


async def list_sales(
    session: AsyncSession, *, terminal_id: uuid.UUID | None = None, limit: int = 20
) -> list[PosSale]:
    """Recent sales for the history/reprint panel (tenant-scoped)."""
    query = select(PosSale).order_by(PosSale.created_at.desc()).limit(min(max(limit, 1), 100))
    if terminal_id is not None:
        query = query.where(PosSale.terminal_id == terminal_id)
    return list((await session.execute(query)).scalars().all())


async def receipt_payload(session: AsyncSession, sale_id: uuid.UUID) -> dict:
    """Everything a receipt needs, ready for a PDF or thermal print."""
    sale = await session.get(PosSale, sale_id)
    if sale is None:
        raise LookupError("Sale not found")
    terminal = await session.get(PosTerminal, sale.terminal_id)
    receipt = (
        await session.execute(select(PosReceipt).where(PosReceipt.sale_id == sale_id))
    ).scalars().first()
    lines = (
        await session.execute(
            select(PosSaleLine).where(PosSaleLine.sale_id == sale_id).order_by(PosSaleLine.line_no)
        )
    ).scalars().all()
    payments = (
        await session.execute(
            select(PosPayment).where(PosPayment.sale_id == sale_id).order_by(PosPayment.payment_seq)
        )
    ).scalars().all()
    return {
        "receipt_id": str(receipt.id) if receipt else None,
        "receipt_number": receipt.receipt_number if receipt else None,
        "printed_count": receipt.printed_count if receipt else 0,
        "sale_id": str(sale.id),
        "sale_number": sale.sale_number,
        "terminal_code": terminal.code if terminal else None,
        "status": sale.status,
        "completed_at": sale.completed_at.isoformat() if sale.completed_at else None,
        "currency_code": sale.currency_code,
        "subtotal": str(sale.subtotal_amount),
        "discount": str(sale.discount_amount),
        "tax": str(sale.tax_amount),
        "tax_inclusive": sale.tax_inclusive,
        "service_charge": str(sale.service_charge_amount),
        "tip": str(sale.tip_amount),
        "total": str(sale.total_amount),
        "lines": [
            {
                "id": str(row.id),
                "description": row.description,
                "quantity": str(row.quantity),
                "unit_price": str(row.unit_price),
                "line_total": str(row.line_total),
            }
            for row in lines
        ],
        "payments": [
            {"method": row.method, "amount": str(row.amount), "paid_at": row.paid_at.isoformat()}
            for row in payments
        ],
    }


async def reprint_receipt(session: AsyncSession, receipt_id: uuid.UUID) -> dict:
    """Count a reprint and return the receipt payload."""
    receipt = (
        await session.execute(select(PosReceipt).where(PosReceipt.id == receipt_id).with_for_update())
    ).scalars().first()
    if receipt is None:
        raise LookupError("Receipt not found")
    receipt.printed_count += 1
    await session.flush()
    return await receipt_payload(session, receipt.sale_id)


async def hold_sale(
    session: AsyncSession,
    *,
    sale_id: uuid.UUID,
    label: str,
    held_by: uuid.UUID,
    note: str | None = None,
    expires_at: datetime | None = None,
) -> HeldSale:
    """Park an open sale so another terminal can resume it."""
    sale = await _locked_sale(session, sale_id)
    if sale.status != "held":
        raise PosError("Only an open sale can be held")
    existing = (
        await session.execute(select(HeldSale).where(HeldSale.sale_id == sale_id))
    ).scalars().first()
    if existing is not None:
        return existing
    row = HeldSale(
        tenant_id=sale.tenant_id,
        sale_id=sale.id,
        terminal_id=sale.terminal_id,
        label=label,
        note=note,
        held_by=held_by,
        expires_at=expires_at,
    )
    session.add(row)
    await session.flush()
    return row


async def resume_sale(
    session: AsyncSession, *, held_sale_id: uuid.UUID, terminal_id: uuid.UUID, shift_id: uuid.UUID
) -> PosSale:
    """Take a parked sale onto this terminal's open shift."""
    held = (
        await session.execute(select(HeldSale).where(HeldSale.id == held_sale_id).with_for_update())
    ).scalars().first()
    if held is None:
        raise LookupError("Held sale not found")
    if held.resumed_at is not None:
        raise PosError("Sale was already resumed")
    sale = await _locked_sale(session, held.sale_id)
    if sale.status != "held":
        raise PosError("Sale is no longer open")
    shift = await session.get(PosShift, shift_id)
    if shift is None or shift.status != "open" or shift.terminal_id != terminal_id:
        raise PosError("Resume requires an open shift on this terminal")
    sale.terminal_id = terminal_id
    sale.shift_id = shift_id
    held.terminal_id = terminal_id
    held.resumed_at = datetime.now(timezone.utc)
    await session.flush()
    return sale


async def list_held_sales(session: AsyncSession, *, terminal_id: uuid.UUID | None = None) -> list[dict]:
    query = (
        select(HeldSale, PosSale)
        .join(PosSale, PosSale.id == HeldSale.sale_id)
        .where(HeldSale.resumed_at.is_(None), PosSale.status == "held")
        .order_by(HeldSale.held_at)
    )
    if terminal_id is not None:
        query = query.where(HeldSale.terminal_id == terminal_id)
    return [
        {
            "held_sale_id": str(held.id),
            "sale_id": str(sale.id),
            "sale_number": sale.sale_number,
            "label": held.label,
            "note": held.note,
            "total_amount": str(sale.total_amount),
            "held_at": held.held_at.isoformat(),
        }
        for held, sale in (await session.execute(query)).all()
    ]
