"""Guests and folio services (DB-05).

Folio balances are derived from lines and allocations; nothing here stores a
mutable balance. Cross-module charges are idempotent by key.
"""
import re
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import DepositPolicy
from app.models.guests import (
    Deposit,
    Folio,
    FolioLine,
    FolioPayment,
    GuestProfile,
    PaymentAllocation,
    Refund,
    ReservationGuest,
)
from app.models.identity import SensitiveActionApproval
from app.models.organization import Property
from app.models.pms_reservation import Reservation


class FolioError(Exception):
    """Raised when a folio cannot be opened or charged."""


class OutstandingBalance(FolioError):
    """Raised when a folio still has a balance at check-out."""


async def find_open_reservation_folio(session: AsyncSession, reservation_id: uuid.UUID) -> Folio | None:
    return (
        await session.execute(
            select(Folio).where(Folio.reservation_id == reservation_id, Folio.status == "open").order_by(Folio.opened_at)
        )
    ).scalars().first()


async def ensure_reservation_folio(
    session: AsyncSession, *, reservation: Reservation, created_by: uuid.UUID
) -> Folio:
    """Return the open folio for a reservation, opening one if none exists."""
    existing = await find_open_reservation_folio(session, reservation.id)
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


async def post_pos_charge(
    session: AsyncSession,
    *,
    folio: Folio,
    sale_id: uuid.UUID,
    amount: Decimal,
    description: str,
    idempotency_key: str,
    created_by: uuid.UUID,
) -> FolioLine:
    """Post a POS room charge to a folio once per key."""
    existing = (
        await session.execute(
            select(FolioLine).where(FolioLine.folio_id == folio.id, FolioLine.idempotency_key == idempotency_key)
        )
    ).scalars().first()
    if existing is not None:
        return existing
    line = FolioLine(
        tenant_id=folio.tenant_id,
        property_id=folio.property_id,
        folio_id=folio.id,
        idempotency_key=idempotency_key,
        line_type="pos_charge",
        source_module="pos",
        source_id=sale_id,
        description=description,
        quantity=Decimal("1.0000"),
        unit_amount=amount,
        amount=amount,
        created_by=created_by,
    )
    session.add(line)
    await session.flush()
    return line


async def get_folio(session: AsyncSession, folio_id: uuid.UUID) -> Folio | None:
    return await session.get(Folio, folio_id)


async def folio_balance(session: AsyncSession, folio_id: uuid.UUID) -> Decimal:
    """Active line total minus captured allocations plus processed refunds (DB-05)."""
    row = (
        await session.execute(
            text(
                """
                SELECT
                  COALESCE((SELECT SUM(l.amount) FROM guests.folio_line l
                            WHERE l.folio_id = :folio_id AND l.status = 'active'), 0)
                  - COALESCE((SELECT SUM(pa.amount) FROM guests.payment_allocation pa
                              JOIN guests.folio_payment p ON p.id = pa.payment_id
                              WHERE p.folio_id = :folio_id AND p.status = 'captured'), 0)
                  + COALESCE((SELECT SUM(r.amount) FROM guests.refund r
                              WHERE r.folio_id = :folio_id AND r.status = 'processed'), 0)
                """
            ),
            {"folio_id": folio_id},
        )
    ).scalar_one()
    return Decimal(row)


async def _line_allocated(session: AsyncSession, folio_line_id: uuid.UUID) -> Decimal:
    return Decimal(
        (
            await session.execute(
                text(
                    """
                    SELECT COALESCE(SUM(pa.amount), 0)
                    FROM guests.payment_allocation pa
                    JOIN guests.folio_payment p ON p.id = pa.payment_id
                    WHERE pa.folio_line_id = :line_id AND p.status = 'captured'
                    """
                ),
                {"line_id": folio_line_id},
            )
        ).scalar_one()
    )


async def record_payment(
    session: AsyncSession,
    *,
    folio: Folio,
    method: str,
    amount: Decimal,
    idempotency_key: str,
    created_by: uuid.UUID,
    reference: str | None = None,
    allocations: list[tuple[uuid.UUID, Decimal]] | None = None,
) -> tuple[object, Decimal]:
    """Record a captured payment and allocate it. Idempotent by folio key."""
    existing = (
        await session.execute(
            select(FolioPayment).where(FolioPayment.folio_id == folio.id, FolioPayment.idempotency_key == idempotency_key)
        )
    ).scalars().first()
    if existing is not None:
        return existing, await folio_balance(session, folio.id)
    if amount <= 0:
        raise FolioError("Payment amount must be positive")

    payment = FolioPayment(
        tenant_id=folio.tenant_id,
        property_id=folio.property_id,
        folio_id=folio.id,
        idempotency_key=idempotency_key,
        method=method,
        amount=amount,
        paid_at=datetime.now(timezone.utc),
        reference=reference,
        created_by=created_by,
    )
    session.add(payment)
    await session.flush()

    lines = list(
        (
            await session.execute(
                select(FolioLine)
                .where(FolioLine.folio_id == folio.id, FolioLine.status == "active")
                .order_by(FolioLine.created_at)
            )
        )
        .scalars()
        .all()
    )
    by_id = {line.id: line for line in lines}
    remaining = amount
    planned = allocations if allocations is not None else None
    if planned is None:
        planned = []
        for line in lines:
            if remaining <= 0:
                break
            open_amount = line.amount - await _line_allocated(session, line.id)
            if open_amount > 0:
                take = min(open_amount, remaining)
                planned.append((line.id, take))
                remaining -= take
        remaining = amount

    for line_id, allocated in planned:
        if line_id not in by_id:
            raise FolioError("Allocation line does not belong to this folio or is not active")
        open_amount = by_id[line_id].amount - await _line_allocated(session, line_id)
        if allocated <= 0:
            raise FolioError("Allocation amount must be positive")
        if allocated > open_amount:
            raise FolioError("Allocation exceeds the line's open amount")
        if allocated > remaining:
            raise FolioError("Allocations exceed the payment amount")
        session.add(
            PaymentAllocation(
                tenant_id=folio.tenant_id,
                property_id=folio.property_id,
                payment_id=payment.id,
                folio_line_id=line_id,
                amount=allocated,
                allocated_at=datetime.now(timezone.utc),
            )
        )
        remaining -= allocated
    await session.flush()
    return payment, await folio_balance(session, folio.id)


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _normalize_email(value: str | None) -> str | None:
    cleaned = _clean_text(value)
    return cleaned.lower() if cleaned else None


def _validate_identity(
    *,
    guest_type: str,
    first_name: str | None,
    last_name: str | None,
    company_name: str | None,
    id_type: str | None,
    id_number: str | None,
) -> None:
    if guest_type not in ("individual", "company"):
        raise FolioError("Guest type must be individual or company")
    if guest_type == "individual" and not (first_name and last_name):
        raise FolioError("Individual guest requires first and last name")
    if guest_type == "company" and not company_name:
        raise FolioError("Company guest requires a company name")
    if bool(id_type) != bool(id_number):
        raise FolioError("Identity document type and number must be provided together")


def guest_display_name(row: GuestProfile | None) -> str:
    if row is None:
        return "Unknown guest"
    if row.company_name:
        return row.company_name
    name = f"{row.first_name or ''} {row.last_name or ''}".strip()
    return name or "Unknown guest"


async def create_guest_profile(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    guest_type: str,
    created_by: uuid.UUID,
    first_name: str | None = None,
    last_name: str | None = None,
    company_name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    id_type: str | None = None,
    id_number: str | None = None,
    date_of_birth: date | None = None,
    address: dict | None = None,
    preferences: dict | None = None,
    user_id: uuid.UUID | None = None,
) -> GuestProfile:
    first_name = _clean_text(first_name)
    last_name = _clean_text(last_name)
    company_name = _clean_text(company_name)
    id_type = _clean_text(id_type)
    id_number = _clean_text(id_number)
    _validate_identity(
        guest_type=guest_type,
        first_name=first_name,
        last_name=last_name,
        company_name=company_name,
        id_type=id_type,
        id_number=id_number,
    )
    profile = GuestProfile(
        tenant_id=tenant_id,
        user_id=user_id,
        guest_type=guest_type,
        first_name=first_name,
        last_name=last_name,
        company_name=company_name,
        email=_normalize_email(email),
        phone=_clean_text(phone),
        id_type=id_type,
        id_number=id_number,
        date_of_birth=date_of_birth,
        address=address or None,
        preferences=preferences or None,
        created_by=created_by,
    )
    session.add(profile)
    await session.flush()
    return profile


async def get_guest_profile(session: AsyncSession, guest_id: uuid.UUID) -> GuestProfile | None:
    return await session.get(GuestProfile, guest_id)


async def update_guest_profile(
    session: AsyncSession, *, profile: GuestProfile, changes: dict
) -> GuestProfile:
    text_fields = ("first_name", "last_name", "company_name", "phone", "id_type", "id_number")
    for field in text_fields:
        if field in changes:
            setattr(profile, field, _clean_text(changes[field]))
    if "email" in changes:
        profile.email = _normalize_email(changes["email"])
    if "guest_type" in changes and changes["guest_type"] is not None:
        profile.guest_type = changes["guest_type"]
    if "status" in changes and changes["status"] is not None:
        profile.status = changes["status"]
    if "date_of_birth" in changes:
        profile.date_of_birth = changes["date_of_birth"]
    if "address" in changes:
        profile.address = changes["address"] or None
    if "preferences" in changes:
        profile.preferences = changes["preferences"] or None
    _validate_identity(
        guest_type=profile.guest_type,
        first_name=profile.first_name,
        last_name=profile.last_name,
        company_name=profile.company_name,
        id_type=profile.id_type,
        id_number=profile.id_number,
    )
    profile.updated_at = datetime.now(timezone.utc)
    await session.flush()
    return profile


async def find_duplicate_guests(
    session: AsyncSession,
    *,
    email: str | None = None,
    phone: str | None = None,
    id_number: str | None = None,
    exclude_id: uuid.UUID | None = None,
) -> list[tuple[GuestProfile, list[str]]]:
    email_norm = _normalize_email(email)
    phone_digits = re.sub(r"[^0-9]", "", phone or "")
    if len(phone_digits) < 6:
        phone_digits = ""
    id_norm = _clean_text(id_number)
    id_norm = id_norm.lower() if id_norm else None

    conditions = []
    if email_norm:
        conditions.append(func.lower(GuestProfile.email) == email_norm)
    if phone_digits:
        conditions.append(func.regexp_replace(GuestProfile.phone, "[^0-9]", "", "g") == phone_digits)
    if id_norm:
        conditions.append(func.lower(GuestProfile.id_number) == id_norm)
    if not conditions:
        return []

    stmt = select(GuestProfile).where(or_(*conditions))
    if exclude_id is not None:
        stmt = stmt.where(GuestProfile.id != exclude_id)
    rows = (
        await session.execute(stmt.order_by(GuestProfile.status, GuestProfile.last_name, GuestProfile.first_name).limit(20))
    ).scalars().all()

    matches: list[tuple[GuestProfile, list[str]]] = []
    for row in rows:
        reasons: list[str] = []
        if email_norm and (row.email or "").strip().lower() == email_norm:
            reasons.append("email")
        if phone_digits and re.sub(r"[^0-9]", "", row.phone or "") == phone_digits:
            reasons.append("phone")
        if id_norm and (row.id_number or "").strip().lower() == id_norm:
            reasons.append("id_number")
        if reasons:
            matches.append((row, reasons))
    return matches


async def list_guest_profiles(
    session: AsyncSession,
    *,
    q: str | None = None,
    status: str | None = None,
    limit: int = 200,
    offset: int = 0,
) -> list[GuestProfile]:
    stmt = select(GuestProfile)
    if status:
        stmt = stmt.where(GuestProfile.status == status)
    needle = _clean_text(q)
    if needle:
        like = f"%{needle.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(func.coalesce(GuestProfile.first_name, "")).like(like),
                func.lower(func.coalesce(GuestProfile.last_name, "")).like(like),
                func.lower(func.coalesce(GuestProfile.company_name, "")).like(like),
                func.lower(func.coalesce(GuestProfile.email, "")).like(like),
                func.lower(func.coalesce(GuestProfile.phone, "")).like(like),
                func.lower(func.coalesce(GuestProfile.id_number, "")).like(like),
            )
        )
    stmt = stmt.order_by(GuestProfile.last_name, GuestProfile.first_name, GuestProfile.company_name).limit(limit).offset(offset)
    return list((await session.execute(stmt)).scalars().all())


async def guest_related(
    session: AsyncSession, guest_id: uuid.UUID
) -> dict[str, list]:
    """Reservations, folios, refunds and deposits attached to a guest profile."""
    guest_reservation_ids = select(ReservationGuest.reservation_id).where(
        ReservationGuest.guest_profile_id == guest_id
    )
    reservations = (
        await session.execute(
            select(Reservation, Property)
            .outerjoin(Property, Property.id == Reservation.property_id)
            .where(or_(Reservation.guest_profile_id == guest_id, Reservation.id.in_(guest_reservation_ids)))
            .order_by(Reservation.check_in_date.desc())
            .limit(100)
        )
    ).all()

    folio_rows = (
        await session.execute(
            select(Folio, Property, Reservation)
            .outerjoin(Property, Property.id == Folio.property_id)
            .outerjoin(Reservation, Reservation.id == Folio.reservation_id)
            .where(Folio.guest_profile_id == guest_id)
            .order_by(Folio.opened_at.desc())
            .limit(100)
        )
    ).all()
    folios = [(folio, prop, reservation, await folio_balance(session, folio.id)) for folio, prop, reservation in folio_rows]

    refunds = (
        await session.execute(
            select(Refund, Folio.code)
            .join(Folio, Folio.id == Refund.folio_id)
            .where(Folio.guest_profile_id == guest_id)
            .order_by(Refund.created_at.desc())
            .limit(100)
        )
    ).all()

    deposits = (
        await session.execute(
            select(Deposit, Folio.code)
            .outerjoin(Folio, Folio.id == Deposit.folio_id)
            .where(Deposit.guest_profile_id == guest_id)
            .order_by(Deposit.received_at.desc())
            .limit(100)
        )
    ).all()

    return {"reservations": reservations, "folios": folios, "refunds": refunds, "deposits": deposits}


async def request_refund(
    session: AsyncSession,
    *,
    folio_id: uuid.UUID,
    amount: Decimal,
    reason: str,
    requested_by: uuid.UUID,
    payment_id: uuid.UUID | None = None,
    deposit_id: uuid.UUID | None = None,
) -> Refund:
    folio = await session.get(Folio, folio_id)
    if folio is None:
        raise FolioError("Folio not found")
    if (payment_id is None) == (deposit_id is None):
        raise FolioError("Exactly one of payment_id or deposit_id is required")
    if amount <= 0:
        raise FolioError("Refund amount must be positive")

    if payment_id is not None:
        payment = await session.get(FolioPayment, payment_id)
        if payment is None or payment.folio_id != folio.id:
            raise FolioError("Payment does not belong to this folio")
        refundable = payment.amount
    else:
        deposit = await session.get(Deposit, deposit_id)
        if deposit is None or deposit.folio_id != folio.id:
            raise FolioError("Deposit does not belong to this folio")
        refundable = deposit.amount
    already = Decimal(
        (
            await session.execute(
                text(
                    "SELECT COALESCE(SUM(amount), 0) FROM guests.refund "
                    "WHERE (payment_id = :payment_id OR deposit_id = :deposit_id) "
                    "AND status IN ('approved', 'processed')"
                ),
                {"payment_id": payment_id, "deposit_id": deposit_id},
            )
        ).scalar_one()
    )
    if amount > refundable - already:
        raise FolioError("Amount exceeds the refundable amount")

    now = datetime.now(timezone.utc)
    approval = SensitiveActionApproval(
        tenant_id=folio.tenant_id,
        action_code="guests.refund",
        resource_type="refund",
        requested_by=requested_by,
        status="pending",
        requested_at=now,
    )
    session.add(approval)
    await session.flush()
    refund = Refund(
        tenant_id=folio.tenant_id,
        property_id=folio.property_id,
        folio_id=folio.id,
        payment_id=payment_id,
        deposit_id=deposit_id,
        approval_id=approval.id,
        amount=amount,
        reason=reason,
        status="pending",
        requested_by=requested_by,
    )
    session.add(refund)
    await session.flush()
    return refund


async def approve_refund(session: AsyncSession, *, refund_id: uuid.UUID, approver_id: uuid.UUID, approve: bool) -> Refund:
    refund = await session.get(Refund, refund_id)
    if refund is None:
        raise LookupError("Refund not found")
    if refund.status != "pending":
        raise FolioError("Only a pending refund can be decided")
    approval = await session.get(SensitiveActionApproval, refund.approval_id)
    now = datetime.now(timezone.utc)
    approval.status = "approved" if approve else "rejected"
    approval.approved_by = approver_id
    approval.decided_at = now
    refund.status = "approved" if approve else "rejected"
    refund.approved_by = approver_id
    await session.flush()
    return refund


async def process_refund(
    session: AsyncSession, *, refund_id: uuid.UUID, finance_reference: str
) -> Refund:
    refund = await session.get(Refund, refund_id)
    if refund is None:
        raise LookupError("Refund not found")
    if refund.status != "approved":
        raise FolioError("Only an approved refund can be processed")
    now = datetime.now(timezone.utc)
    refund.status = "processed"
    refund.processed_at = now
    refund.finance_reference = finance_reference
    if refund.payment_id is not None:
        payment = await session.get(FolioPayment, refund.payment_id)
        payment.status = "refunded"
    else:
        deposit = await session.get(Deposit, refund.deposit_id)
        deposit.status = "refunded"
        deposit.refunded_at = now
    await session.flush()
    return refund


async def record_deposit(
    session: AsyncSession,
    *,
    folio: Folio,
    amount: Decimal,
    method: str,
    created_by: uuid.UUID,
    reference: str | None = None,
) -> Deposit:
    """Record a held guest deposit against an open folio using an active policy."""
    if folio.status != "open":
        raise FolioError("Folio is not open")
    if amount <= 0:
        raise FolioError("Deposit amount must be positive")
    policy = (
        await session.execute(
            select(DepositPolicy).where(DepositPolicy.status == "active").order_by(DepositPolicy.code).limit(1)
        )
    ).scalars().first()
    if policy is None:
        raise FolioError("No active deposit policy configured")
    deposit = Deposit(
        tenant_id=folio.tenant_id,
        property_id=folio.property_id,
        guest_profile_id=folio.guest_profile_id,
        reservation_id=folio.reservation_id,
        folio_id=folio.id,
        amount=amount,
        deposit_policy_code=policy.code,
        received_at=datetime.now(timezone.utc),
        method=method,
        reference=reference,
        status="held",
        created_by=created_by,
    )
    session.add(deposit)
    await session.flush()
    return deposit


async def apply_deposit(session: AsyncSession, *, deposit_id: uuid.UUID) -> Deposit:
    deposit = await session.get(Deposit, deposit_id)
    if deposit is None:
        raise LookupError("Deposit not found")
    if deposit.status != "held":
        raise FolioError("Only a held deposit can be applied")
    if deposit.folio_id is None:
        raise FolioError("Deposit has no folio to apply to")
    folio = await session.get(Folio, deposit.folio_id)
    if folio is None:
        raise FolioError("Folio not found")
    if folio.status != "open":
        raise FolioError("Folio is not open")
    deposit.status = "applied"
    deposit.applied_at = datetime.now(timezone.utc)
    existing_payment = (
        await session.execute(select(FolioPayment).where(FolioPayment.deposit_id == deposit.id))
    ).scalars().first()
    if existing_payment is None:
        await record_payment(
            session,
            folio=folio,
            method="deposit",
            amount=deposit.amount,
            idempotency_key=f"deposit:{deposit.id}",
            created_by=deposit.created_by,
            reference=deposit.reference,
        )
    await session.flush()
    return deposit


async def void_folio_line(session: AsyncSession, *, line_id: uuid.UUID, created_by: uuid.UUID) -> FolioLine:
    """Void a folio line by posting an immutable reversal line."""
    line = await session.get(FolioLine, line_id)
    if line is None:
        raise LookupError("Folio line not found")
    if line.status != "active":
        raise FolioError("Only an active line can be voided")
    existing = (
        await session.execute(select(FolioLine.id).where(FolioLine.reversal_of_line_id == line.id))
    ).first()
    if existing is not None:
        raise FolioError("Line is already reversed")
    folio = await session.get(Folio, line.folio_id)
    if folio is None or folio.status != "open":
        raise FolioError("Folio is not open")
    reversal = FolioLine(
        tenant_id=line.tenant_id,
        property_id=line.property_id,
        folio_id=line.folio_id,
        idempotency_key=f"reversal:{line.id}",
        line_type="reversal",
        source_module="manual",
        source_id=line.id,
        description=f"Reversal of {line.description[:200]}",
        quantity=Decimal("1.0000"),
        unit_amount=line.amount,
        discount_amount=Decimal("0"),
        tax_rate=Decimal("0"),
        tax_amount=Decimal("0"),
        amount=-line.amount,
        reversal_of_line_id=line.id,
        created_by=created_by,
    )
    session.add(reversal)
    await session.flush()
    return reversal
