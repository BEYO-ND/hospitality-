"""Guests and folio services (DB-05).

Folio balances are derived from lines and allocations; nothing here stores a
mutable balance. Cross-module charges are idempotent by key.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guests import Folio, FolioLine
from app.models.pms_reservation import Reservation


class FolioError(Exception):
    """Raised when a folio cannot be opened or charged."""


async def ensure_reservation_folio(
    session: AsyncSession, *, reservation: Reservation, created_by: uuid.UUID
) -> Folio:
    """Return the open folio for a reservation, opening one if none exists."""
    existing = (
        await session.execute(
            select(Folio).where(Folio.reservation_id == reservation.id, Folio.status == "open").order_by(Folio.opened_at)
        )
    ).scalars().first()
    if existing is not None:
        return existing

    mapping = (
        await session.execute(
            text(
                """
                SELECT ple.legal_entity_id, ab.id AS accounting_book_id
                FROM property.property_legal_entity ple
                JOIN finance.accounting_book ab
                  ON ab.tenant_id = ple.tenant_id AND ab.legal_entity_id = ple.legal_entity_id
                WHERE ple.tenant_id = :tenant_id AND ple.property_id = :property_id
                  AND ple.is_primary = true AND ple.effective_to IS NULL
                  AND ple.effective_from <= CURRENT_DATE
                  AND ab.book_type = 'operational' AND ab.status = 'active'
                LIMIT 1
                """
            ),
            {"tenant_id": reservation.tenant_id, "property_id": reservation.property_id},
        )
    ).first()
    if mapping is None:
        raise FolioError("No active primary legal entity with an operational accounting book for this property")

    folio = Folio(
        tenant_id=reservation.tenant_id,
        property_id=reservation.property_id,
        code=f"FOL-{uuid.uuid4().hex[:10].upper()}",
        guest_profile_id=reservation.guest_profile_id,
        reservation_id=reservation.id,
        legal_entity_id=mapping.legal_entity_id,
        accounting_book_id=mapping.accounting_book_id,
        source_type="reservation",
        opened_at=datetime.now(timezone.utc),
        created_by=created_by,
    )
    session.add(folio)
    await session.flush()
    return folio


async def post_room_charge(
    session: AsyncSession, *, folio: Folio, reservation: Reservation, created_by: uuid.UUID
) -> FolioLine:
    """Post the room charge once per reservation (idempotent by key)."""
    key = f"reservation:{reservation.id}:room"
    existing = (
        await session.execute(select(FolioLine).where(FolioLine.folio_id == folio.id, FolioLine.idempotency_key == key))
    ).scalars().first()
    if existing is not None:
        return existing

    net_room = reservation.base_amount - reservation.discount_amount
    line = FolioLine(
        tenant_id=folio.tenant_id,
        property_id=folio.property_id,
        folio_id=folio.id,
        idempotency_key=key,
        line_type="room_charge",
        source_module="pms",
        source_id=reservation.id,
        description=f"Room charge {reservation.code}",
        quantity=Decimal("1.0000"),
        unit_amount=net_room,
        discount_amount=Decimal("0"),
        tax_rate=reservation.tax_rate,
        tax_amount=reservation.tax_amount,
        amount=net_room + reservation.tax_amount,
        tax_code_id=reservation.tax_code_id,
        created_by=created_by,
    )
    session.add(line)
    await session.flush()
    return line
