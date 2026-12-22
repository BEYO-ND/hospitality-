"""Integration test: guest profiles, folios, deposits and payments.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.finance import AccountingBook
from app.models.guests import Deposit, Folio, FolioLine, FolioPayment, GuestProfile, PaymentAllocation
from app.models.identity import User
from app.models.organization import LegalEntity, Organization, Property
from app.models.pms import AccommodationCategory
from app.models.pms_reservation import Reservation
from app.models.tenancy import Tenant
from app.services.guests import post_pos_charge
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"gst-one-{suffix}", name="Guest One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"gst-two-{suffix}", name="Guest Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"gst-{suffix}@example.com", display_name="Guest User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            category = AccommodationCategory(tenant_id=t1, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=u1)
            session.add(category)
            await session.flush()
            entity = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=u1)
            guest = GuestProfile(tenant_id=t1, guest_type="individual", first_name="Ada", last_name="Guest", id_type="passport", id_number="X123", created_by=u1)
            session.add_all([entity, guest])
            await session.flush()
            book = AccountingBook(tenant_id=t1, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=u1)
            session.add(book)
            await session.flush()
            property_id, category_id, entity_id, guest_id, book_id = prop.id, category.id, entity.id, guest.id, book.id
            session.add(
                Reservation(
                    tenant_id=t1,
                    property_id=property_id,
                    code="R1",
                    guest_profile_id=guest_id,
                    accommodation_category_id=category_id,
                    status_code="tentative",
                    check_in_date=date(2027, 1, 10),
                    check_out_date=date(2027, 1, 12),
                    tentative_expires_at=datetime.now(timezone.utc),
                    base_amount=Decimal("100.0000"),
                    total_amount=Decimal("100.0000"),
                    created_by=u1,
                )
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    Reservation(
                        tenant_id=t1,
                        property_id=property_id,
                        code="R2",
                        guest_profile_id=uuid.uuid4(),
                        accommodation_category_id=category_id,
                        status_code="tentative",
                        check_in_date=date(2027, 2, 10),
                        check_out_date=date(2027, 2, 12),
                        tentative_expires_at=datetime.now(timezone.utc),
                        base_amount=Decimal("100.0000"),
                        total_amount=Decimal("100.0000"),
                        created_by=u1,
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            folio = Folio(
                tenant_id=t1,
                property_id=property_id,
                code="F1",
                guest_profile_id=guest_id,
                legal_entity_id=entity_id,
                accounting_book_id=book_id,
                source_type="walk_in",
                opened_at=datetime.now(timezone.utc),
                created_by=u1,
            )
            session.add(folio)
            await session.flush()
            line = FolioLine(
                tenant_id=t1,
                property_id=property_id,
                folio_id=folio.id,
                idempotency_key="line-1",
                line_type="extra_charge",
                source_module="manual",
                description="Minibar",
                quantity=Decimal("1.0000"),
                unit_amount=Decimal("10.0000"),
                amount=Decimal("10.0000"),
                created_by=u1,
            )
            deposit = Deposit(
                tenant_id=t1,
                property_id=property_id,
                guest_profile_id=guest_id,
                folio_id=folio.id,
                amount=Decimal("50.0000"),
                deposit_policy_code="standard",
                received_at=datetime.now(timezone.utc),
                method="cash",
                created_by=u1,
            )
            session.add_all([line, deposit])
            await session.flush()
            payment = FolioPayment(
                tenant_id=t1,
                property_id=property_id,
                folio_id=folio.id,
                deposit_id=deposit.id,
                idempotency_key="pay-1",
                method="deposit",
                amount=Decimal("50.0000"),
                paid_at=datetime.now(timezone.utc),
                created_by=u1,
            )
            session.add(payment)
            await session.flush()
            session.add(
                PaymentAllocation(
                    tenant_id=t1,
                    property_id=property_id,
                    payment_id=payment.id,
                    folio_line_id=line.id,
                    amount=Decimal("10.0000"),
                    allocated_at=datetime.now(timezone.utc),
                )
            )
            deposit_id = deposit.id

            # POS room charge lands on the folio once per key.
            pos_charge = await post_pos_charge(
                session,
                folio=folio,
                sale_id=uuid.uuid4(),
                amount=Decimal("7.0000"),
                description="POS S-1",
                idempotency_key="pos:test-1",
                created_by=u1,
            )
            replayed = await post_pos_charge(
                session,
                folio=folio,
                sale_id=uuid.uuid4(),
                amount=Decimal("7.0000"),
                description="POS S-1",
                idempotency_key="pos:test-1",
                created_by=u1,
            )
            assert replayed.id == pos_charge.id
            assert pos_charge.source_module == "pos"

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    FolioLine(
                        tenant_id=t1,
                        property_id=property_id,
                        folio_id=(await session.execute(text("SELECT id FROM guests.folio"))).scalar_one(),
                        idempotency_key="line-1",
                        line_type="extra_charge",
                        source_module="manual",
                        description="Duplicate",
                        quantity=Decimal("1.0000"),
                        unit_amount=Decimal("1.0000"),
                        amount=Decimal("1.0000"),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    FolioPayment(
                        tenant_id=t1,
                        property_id=property_id,
                        folio_id=(await session.execute(text("SELECT id FROM guests.folio"))).scalar_one(),
                        deposit_id=deposit_id,
                        idempotency_key="pay-2",
                        method="deposit",
                        amount=Decimal("1.0000"),
                        paid_at=datetime.now(timezone.utc),
                        created_by=u1,
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            allocations = (await session.execute(text("SELECT amount FROM guests.payment_allocation"))).scalar_one()
            assert allocations == Decimal("10.0000")

        async with tenant_session(t2) as session:
            profiles = (await session.execute(text("SELECT count(*) FROM guests.guest_profile"))).scalar_one()
            assert profiles == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (PaymentAllocation, FolioPayment, Deposit, FolioLine, Folio, AccountingBook):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Reservation).where(Reservation.tenant_id == tenant_id))
                await session.execute(delete(GuestProfile).where(GuestProfile.tenant_id == tenant_id))
                await session.execute(delete(AccommodationCategory).where(AccommodationCategory.tenant_id == tenant_id))
                await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
                await session.execute(delete(LegalEntity).where(LegalEntity.tenant_id == tenant_id))
                await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == u1))
            await session.execute(delete(Tenant).where(Tenant.id.in_([t1, t2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_guests_folios_and_payments() -> None:
    asyncio.run(_run())
