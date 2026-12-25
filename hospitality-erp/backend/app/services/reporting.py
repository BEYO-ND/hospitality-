"""Reporting projections from outbox events (R-18).

Runs in a verified tenant context. Projections are recomputed from the source
of truth for the affected bucket, which makes them idempotent: replaying the
same event produces the same read model.
"""
import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integrations import OutboxEvent

PROJECTION_CONSUMER = "reporting_projection"


async def _checkpoint(session: AsyncSession, event: OutboxEvent) -> None:
    await session.execute(
        text(
            """
            INSERT INTO reporting.projection_checkpoint
                (tenant_id, consumer_name, last_event_id, last_occurred_at, processed_count, updated_at)
            VALUES (:tenant_id, :name, :event_id, :occurred_at, 1, now())
            ON CONFLICT (tenant_id, consumer_name) DO UPDATE
            SET last_event_id = EXCLUDED.last_event_id,
                last_occurred_at = EXCLUDED.last_occurred_at,
                processed_count = reporting.projection_checkpoint.processed_count + 1,
                updated_at = now()
            """
        ),
        {"tenant_id": event.tenant_id, "name": PROJECTION_CONSUMER, "event_id": event.event_id, "occurred_at": event.occurred_at},
    )


async def project_occupancy(
    session: AsyncSession, *, tenant_id: uuid.UUID, property_id: uuid.UUID, start_date: date, end_date: date
) -> None:
    """Recompute blocking reservations for a date range (check-out exclusive)."""
    await session.execute(
        text(
            """
            DELETE FROM reporting.occupancy_daily
            WHERE tenant_id = :tenant_id AND property_id = :property_id
              AND stay_date BETWEEN :start_date AND :end_date
            """
        ),
        {"tenant_id": tenant_id, "property_id": property_id, "start_date": start_date, "end_date": end_date},
    )
    await session.execute(
        text(
            """
            INSERT INTO reporting.occupancy_daily (tenant_id, property_id, stay_date, rooms_occupied)
            SELECT r.tenant_id, r.property_id, d::date, count(*)
            FROM pms.reservation r
            CROSS JOIN LATERAL generate_series(r.check_in_date, r.check_out_date - 1, interval '1 day') AS d
            WHERE r.tenant_id = :tenant_id AND r.property_id = :property_id
              AND r.status_code = 'checked_in'
              AND d::date BETWEEN :start_date AND :end_date
            GROUP BY r.tenant_id, r.property_id, d::date
            """
        ),
        {"tenant_id": tenant_id, "property_id": property_id, "start_date": start_date, "end_date": end_date},
    )


async def project_revenue(
    session: AsyncSession, *, tenant_id: uuid.UUID, property_id: uuid.UUID, start_date: date, end_date: date
) -> None:
    """Recompute folio-line revenue by day and line type."""
    await session.execute(
        text(
            """
            DELETE FROM reporting.revenue_daily
            WHERE tenant_id = :tenant_id AND property_id = :property_id
              AND business_date BETWEEN :start_date AND :end_date
            """
        ),
        {"tenant_id": tenant_id, "property_id": property_id, "start_date": start_date, "end_date": end_date},
    )
    await session.execute(
        text(
            """
            INSERT INTO reporting.revenue_daily (tenant_id, property_id, business_date, line_type, amount)
            SELECT l.tenant_id, l.property_id, l.created_at::date, l.line_type, sum(l.amount)
            FROM guests.folio_line l
            WHERE l.tenant_id = :tenant_id AND l.property_id = :property_id
              AND l.status = 'active'
              AND l.created_at::date BETWEEN :start_date AND :end_date
            GROUP BY l.tenant_id, l.property_id, l.created_at::date, l.line_type
            """
        ),
        {"tenant_id": tenant_id, "property_id": property_id, "start_date": start_date, "end_date": end_date},
    )


async def project_stock(session: AsyncSession, *, tenant_id: uuid.UUID) -> None:
    """Recompute stock quantity and weighted-average value per item/warehouse."""
    await session.execute(text("DELETE FROM reporting.stock_value WHERE tenant_id = :tenant_id"), {"tenant_id": tenant_id})
    await session.execute(
        text(
            """
            INSERT INTO reporting.stock_value (tenant_id, item_id, warehouse_id, quantity, value_amount)
            SELECT b.tenant_id, b.item_id, b.warehouse_id, sum(b.quantity), sum(b.quantity * b.average_cost)
            FROM inventory.stock_balance b
            WHERE b.tenant_id = :tenant_id
            GROUP BY b.tenant_id, b.item_id, b.warehouse_id
            """
        ),
        {"tenant_id": tenant_id},
    )


async def project_event(session: AsyncSession, *, event: OutboxEvent) -> None:
    """Update the affected read model for one event, then checkpoint it."""
    if event.event_type.startswith("reservation."):
        reservation = (
            await session.execute(
                text("SELECT property_id, check_in_date, check_out_date FROM pms.reservation WHERE id = :id"),
                {"id": event.aggregate_id},
            )
        ).first()
        if reservation is not None:
            start_date = reservation.check_in_date
            end_date = reservation.check_out_date
            payload = event.payload or {}
            old_start = payload.get("old_check_in_date")
            old_end = payload.get("old_check_out_date")
            if old_start:
                start_date = min(start_date, date.fromisoformat(old_start))
            if old_end:
                end_date = max(end_date, date.fromisoformat(old_end))
            await project_occupancy(
                session,
                tenant_id=event.tenant_id,
                property_id=reservation.property_id,
                start_date=start_date,
                end_date=end_date,
            )
    elif event.event_type.startswith("folio."):
        if event.property_id is not None:
            today = datetime.now(timezone.utc).date()
            await project_revenue(
                session,
                tenant_id=event.tenant_id,
                property_id=event.property_id,
                start_date=today - timedelta(days=31),
                end_date=today,
            )
    elif event.event_type.startswith("inventory."):
        await project_stock(session, tenant_id=event.tenant_id)

    await _checkpoint(session, event)
