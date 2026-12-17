"""Inventory movement services (DB-08).

Every quantity change is a signed, idempotent stock_movement; balances are
updated in the same transaction with weighted-average costing (R-04).
"""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.inventory import Item, StockBalance, StockMovement

INBOUND_TYPES = {"receipt", "transfer_in"}
OUTBOUND_TYPES = {"issue", "transfer_out", "consumption"}


class InventoryError(Exception):
    """Base class for inventory failures."""


class InsufficientStock(InventoryError):
    pass


class UnknownConversion(InventoryError):
    pass


async def _to_base_quantity(
    session: AsyncSession, *, tenant_id: uuid.UUID, item: Item, uom_id: uuid.UUID, quantity: Decimal
) -> Decimal:
    if uom_id == item.base_uom_id:
        return quantity
    factor = (
        await session.execute(
            text(
                """
                SELECT factor FROM inventory.uom_conversion
                WHERE tenant_id = :tenant_id AND from_uom_id = :from_id AND to_uom_id = :to_id
                  AND status = 'active' AND effective_from <= CURRENT_DATE
                  AND (effective_to IS NULL OR effective_to >= CURRENT_DATE)
                ORDER BY effective_from DESC LIMIT 1
                """
            ),
            {"tenant_id": tenant_id, "from_id": uom_id, "to_id": item.base_uom_id},
        )
    ).scalar_one_or_none()
    if factor is None:
        raise UnknownConversion("No active UoM conversion to the item base unit")
    return (quantity * Decimal(factor)).quantize(Decimal("0.0001"))


async def post_movement(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    item_id: uuid.UUID,
    warehouse_id: uuid.UUID,
    uom_id: uuid.UUID,
    movement_type: str,
    quantity: Decimal,
    source_module: str,
    idempotency_key: str,
    created_by: uuid.UUID,
    unit_cost: Decimal | None = None,
    location_id: uuid.UUID | None = None,
    batch_id: uuid.UUID | None = None,
    movement_date: date | None = None,
) -> StockMovement:
    """Post one idempotent signed movement and update the balance."""
    existing = (
        await session.execute(
            select(StockMovement).where(
                StockMovement.tenant_id == tenant_id,
                StockMovement.source_module == source_module,
                StockMovement.idempotency_key == idempotency_key,
            )
        )
    ).scalars().first()
    if existing is not None:
        return existing
    if quantity <= 0:
        raise InventoryError("Quantity must be positive; the sign comes from the movement type")

    item = await session.get(Item, item_id)
    if item is None:
        raise InventoryError("Item not found")
    if item.property_id is not None and item.property_id != property_id:
        raise InventoryError("Item belongs to another property")

    base_quantity = await _to_base_quantity(session, tenant_id=tenant_id, item=item, uom_id=uom_id, quantity=quantity)
    signed = -base_quantity if movement_type in OUTBOUND_TYPES else base_quantity

    balance = (
        await session.execute(
            select(StockBalance)
            .where(
                StockBalance.tenant_id == tenant_id,
                StockBalance.item_id == item_id,
                StockBalance.warehouse_id == warehouse_id,
                StockBalance.location_id.is_(None) if location_id is None else StockBalance.location_id == location_id,
                StockBalance.batch_id.is_(None) if batch_id is None else StockBalance.batch_id == batch_id,
            )
            .with_for_update()
        )
    ).scalars().first()

    if balance is None:
        balance = StockBalance(
            tenant_id=tenant_id,
            item_id=item_id,
            warehouse_id=warehouse_id,
            location_id=location_id,
            batch_id=batch_id,
            quantity=Decimal("0"),
            average_cost=Decimal("0"),
        )
        session.add(balance)
        await session.flush()

    new_quantity = balance.quantity + signed
    if new_quantity < 0:
        raise InsufficientStock(f"Available quantity is {balance.quantity}")

    if signed > 0:
        cost = unit_cost if unit_cost is not None else Decimal("0")
        total_value = balance.quantity * balance.average_cost + signed * cost
        balance.average_cost = (total_value / new_quantity).quantize(Decimal("0.0001")) if new_quantity else Decimal("0")
        effective_cost = cost
    else:
        effective_cost = balance.average_cost
    balance.quantity = new_quantity

    movement = StockMovement(
        tenant_id=tenant_id,
        property_id=property_id,
        idempotency_key=idempotency_key,
        movement_type=movement_type,
        source_module=source_module,
        item_id=item_id,
        warehouse_id=warehouse_id,
        location_id=location_id,
        batch_id=batch_id,
        uom_id=uom_id,
        quantity=signed,
        unit_cost=effective_cost,
        total_cost=(abs(signed) * effective_cost).quantize(Decimal("0.0001")),
        movement_date=movement_date or datetime.now(timezone.utc).date(),
        posted_at=datetime.now(timezone.utc),
        created_by=created_by,
    )
    session.add(movement)
    await session.flush()
    balance.last_movement_id = movement.id
    await session.flush()
    return movement
