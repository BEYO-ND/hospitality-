"""Procurement services (DB-09): request -> approval -> order -> receipt."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.procurement import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseApproval,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseRequest,
    PurchaseRequestLine,
)
from app.services import inventory as inventory_service
from app.services.outbox import emit_event


class ProcurementError(Exception):
    """Base class for procurement failures."""


async def create_request(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    requested_by: uuid.UUID,
    lines: list[dict],
    department_id: uuid.UUID | None = None,
    needed_by: date | None = None,
    request_number: str | None = None,
) -> PurchaseRequest:
    request = PurchaseRequest(
        tenant_id=tenant_id,
        property_id=property_id,
        department_id=department_id,
        request_number=request_number or f"PR-{uuid.uuid4().hex[:8].upper()}",
        requested_by=requested_by,
        needed_by=needed_by,
        status="draft",
    )
    session.add(request)
    await session.flush()
    for index, line in enumerate(lines, start=1):
        session.add(
            PurchaseRequestLine(
                tenant_id=tenant_id,
                property_id=property_id,
                purchase_request_id=request.id,
                line_no=index,
                inventory_item_id=line.get("inventory_item_id"),
                description=line["description"],
                uom_id=line.get("uom_id"),
                quantity=Decimal(line["quantity"]),
                estimated_unit_cost=Decimal(line["estimated_unit_cost"]),
                tax_code_id=line.get("tax_code_id"),
            )
        )
    await session.flush()
    return request


async def submit_request(session: AsyncSession, *, request_id: uuid.UUID) -> PurchaseRequest:
    request = await session.get(PurchaseRequest, request_id)
    if request is None:
        raise LookupError("Purchase request not found")
    if request.status != "draft":
        raise ProcurementError("Only a draft request can be submitted")
    request.status = "submitted"
    await session.flush()
    return request


async def approve_request(
    session: AsyncSession, *, request_id: uuid.UUID, approver_id: uuid.UUID, decision: str
) -> PurchaseRequest:
    if decision not in ("approved", "rejected"):
        raise ProcurementError("Decision must be approved or rejected")
    request = await session.get(PurchaseRequest, request_id)
    if request is None:
        raise LookupError("Purchase request not found")
    if request.status != "submitted":
        raise ProcurementError("Only a submitted request can be decided")
    step = (
        await session.execute(
            text("SELECT COALESCE(MAX(step_no), 0) + 1 FROM procurement.purchase_approval WHERE purchase_request_id = :id"),
            {"id": request_id},
        )
    ).scalar_one()
    session.add(
        PurchaseApproval(
            tenant_id=request.tenant_id,
            property_id=request.property_id,
            purchase_request_id=request.id,
            approver_id=approver_id,
            step_no=step,
            decision=decision,
            decided_at=datetime.now(timezone.utc),
        )
    )
    request.status = "approved" if decision == "approved" else "rejected"
    await session.flush()
    return request


async def create_order_from_request(
    session: AsyncSession,
    *,
    request_id: uuid.UUID,
    supplier_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    created_by: uuid.UUID,
) -> PurchaseOrder:
    request = await session.get(PurchaseRequest, request_id)
    if request is None:
        raise LookupError("Purchase request not found")
    if request.status != "approved":
        raise ProcurementError("Only an approved request can be ordered")
    lines = list(
        (
            await session.execute(
                select(PurchaseRequestLine).where(PurchaseRequestLine.purchase_request_id == request.id).order_by(PurchaseRequestLine.line_no)
            )
        )
        .scalars()
        .all()
    )
    order = PurchaseOrder(
        tenant_id=request.tenant_id,
        property_id=request.property_id,
        legal_entity_id=legal_entity_id,
        supplier_id=supplier_id,
        purchase_request_id=request.id,
        order_number=f"PO-{uuid.uuid4().hex[:8].upper()}",
        order_date=date.today(),
        created_by=created_by,
    )
    session.add(order)
    await session.flush()
    for line in lines:
        if line.inventory_item_id is None or line.uom_id is None:
            raise ProcurementError("Only goods lines can be ordered")
        session.add(
            PurchaseOrderLine(
                tenant_id=request.tenant_id,
                property_id=request.property_id,
                purchase_order_id=order.id,
                line_no=line.line_no,
                inventory_item_id=line.inventory_item_id,
                uom_id=line.uom_id,
                ordered_quantity=line.quantity,
                unit_cost=line.estimated_unit_cost,
                tax_code_id=line.tax_code_id,
            )
        )
    request.status = "ordered"
    await session.flush()
    return order


async def issue_order(session: AsyncSession, *, order_id: uuid.UUID, issued_by: uuid.UUID) -> PurchaseOrder:
    order = await session.get(PurchaseOrder, order_id)
    if order is None:
        raise LookupError("Purchase order not found")
    if order.status not in ("draft", "approved"):
        raise ProcurementError("Order is not issuable in its current status")
    order.status = "issued"
    order.issued_by = issued_by
    await session.flush()
    return order


async def create_goods_receipt(
    session: AsyncSession,
    *,
    order_id: uuid.UUID,
    warehouse_id: uuid.UUID,
    receipt_number: str,
    posted_by: uuid.UUID,
    lines: list[dict],
) -> GoodsReceipt:
    order = await session.get(PurchaseOrder, order_id)
    if order is None:
        raise LookupError("Purchase order not found")
    if order.status not in ("issued", "partially_received"):
        raise ProcurementError("Order has not been issued")

    receipt = GoodsReceipt(
        tenant_id=order.tenant_id,
        property_id=order.property_id,
        legal_entity_id=order.legal_entity_id,
        supplier_id=order.supplier_id,
        purchase_order_id=order.id,
        warehouse_id=warehouse_id,
        receipt_number=receipt_number,
        received_date=date.today(),
        status="posted",
        posted_by=posted_by,
        created_by=posted_by,
    )
    session.add(receipt)
    await session.flush()

    for index, line in enumerate(lines, start=1):
        po_line = await session.get(PurchaseOrderLine, line["purchase_order_line_id"])
        if po_line is None or po_line.purchase_order_id != order.id:
            raise ProcurementError("Unknown purchase order line")
        quantity = Decimal(line["quantity"])
        if po_line.received_quantity + quantity > po_line.ordered_quantity:
            raise ProcurementError("Received quantity exceeds ordered quantity")
        movement = await inventory_service.post_movement(
            session,
            tenant_id=order.tenant_id,
            property_id=order.property_id,
            item_id=po_line.inventory_item_id,
            warehouse_id=warehouse_id,
            uom_id=po_line.uom_id,
            movement_type="receipt",
            quantity=quantity,
            unit_cost=Decimal(line.get("unit_cost", po_line.unit_cost)),
            source_module="procurement",
            idempotency_key=f"receipt:{receipt.id}:{index}",
            created_by=posted_by,
            location_id=line.get("location_id"),
            batch_id=line.get("batch_id"),
        )
        session.add(
            GoodsReceiptLine(
                tenant_id=order.tenant_id,
                property_id=order.property_id,
                goods_receipt_id=receipt.id,
                purchase_order_line_id=po_line.id,
                inventory_item_id=po_line.inventory_item_id,
                uom_id=po_line.uom_id,
                location_id=line.get("location_id"),
                batch_id=line.get("batch_id"),
                stock_movement_id=movement.id,
                line_no=index,
                received_quantity=quantity,
                unit_cost=movement.unit_cost,
                total_cost=movement.total_cost,
            )
        )
        po_line.received_quantity += quantity

    all_received = (
        await session.execute(
            select(PurchaseOrderLine).where(
                PurchaseOrderLine.purchase_order_id == order.id,
                PurchaseOrderLine.received_quantity < PurchaseOrderLine.ordered_quantity,
            )
        )
    ).scalars().first() is None
    order.status = "received" if all_received else "partially_received"
    await session.flush()
    await emit_event(
        session,
        tenant_id=order.tenant_id,
        event_type="goods_receipt.posted",
        aggregate_type="goods_receipt",
        aggregate_id=receipt.id,
        property_id=order.property_id,
        payload={"receipt_id": str(receipt.id), "purchase_order_id": str(order.id)},
    )
    return receipt
