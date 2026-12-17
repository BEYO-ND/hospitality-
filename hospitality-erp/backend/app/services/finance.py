"""Finance AP/AR and payment services (DB-11)."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import ApInvoice, ArInvoice, Payment, PaymentAllocation


class FinanceError(Exception):
    """Base class for finance document failures."""


async def create_ap_invoice(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    supplier_id: uuid.UUID,
    invoice_number: str,
    invoice_date: date,
    total_amount: Decimal,
    created_by: uuid.UUID,
    due_date: date | None = None,
    journal_entry_id: uuid.UUID | None = None,
) -> ApInvoice:
    if total_amount < 0:
        raise FinanceError("Amount cannot be negative")
    row = ApInvoice(
        tenant_id=tenant_id,
        property_id=property_id,
        legal_entity_id=legal_entity_id,
        accounting_book_id=accounting_book_id,
        supplier_id=supplier_id,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        total_amount=total_amount,
        balance_amount=total_amount,
        journal_entry_id=journal_entry_id,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def create_ar_invoice(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    customer_type: str,
    invoice_number: str,
    invoice_date: date,
    total_amount: Decimal,
    created_by: uuid.UUID,
    due_date: date | None = None,
    folio_id: uuid.UUID | None = None,
    journal_entry_id: uuid.UUID | None = None,
) -> ArInvoice:
    if total_amount < 0:
        raise FinanceError("Amount cannot be negative")
    row = ArInvoice(
        tenant_id=tenant_id,
        property_id=property_id,
        legal_entity_id=legal_entity_id,
        accounting_book_id=accounting_book_id,
        folio_id=folio_id,
        customer_type=customer_type,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        total_amount=total_amount,
        balance_amount=total_amount,
        journal_entry_id=journal_entry_id,
    )
    session.add(row)
    await session.flush()
    return row


async def record_payment(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    payment_type: str,
    amount: Decimal,
    paid_at: datetime,
    source_module: str,
    idempotency_key: str,
    created_by: uuid.UUID,
    allocations: list[tuple[str, uuid.UUID, Decimal]] | None = None,
    bank_account_id: uuid.UUID | None = None,
    supplier_id: uuid.UUID | None = None,
    folio_payment_id: uuid.UUID | None = None,
    accounting_book_id: uuid.UUID | None = None,
) -> Payment:
    """Record a payment and allocate it to AP or AR invoices.

    Each allocation is (kind, invoice_id, amount) with kind 'ap' or 'ar'.
    """
    existing = (
        await session.execute(
            select(Payment).where(
                Payment.tenant_id == tenant_id,
                Payment.source_module == source_module,
                Payment.idempotency_key == idempotency_key,
            )
        )
    ).scalars().first()
    if existing is not None:
        return existing
    if amount <= 0:
        raise FinanceError("Payment amount must be positive")
    direction = "outbound" if payment_type in ("ap", "refund") else "inbound"
    payment = Payment(
        tenant_id=tenant_id,
        payment_type=payment_type,
        direction=direction,
        legal_entity_id=legal_entity_id,
        bank_account_id=bank_account_id,
        supplier_id=supplier_id,
        folio_payment_id=folio_payment_id,
        accounting_book_id=accounting_book_id,
        amount=amount,
        paid_at=paid_at,
        status="approved",
        source_module=source_module,
        idempotency_key=idempotency_key,
        created_by=created_by,
    )
    session.add(payment)
    await session.flush()

    remaining = amount
    for kind, invoice_id, allocated in allocations or []:
        if allocated <= 0:
            raise FinanceError("Allocation amount must be positive")
        if allocated > remaining:
            raise FinanceError("Allocations exceed the payment amount")
        if kind == "ap":
            invoice = await session.get(ApInvoice, invoice_id)
        elif kind == "ar":
            invoice = await session.get(ArInvoice, invoice_id)
        else:
            raise FinanceError("Allocation kind must be ap or ar")
        if invoice is None:
            raise FinanceError("Invoice not found")
        if allocated > invoice.balance_amount:
            raise FinanceError("Allocation exceeds the invoice balance")
        session.add(
            PaymentAllocation(
                tenant_id=tenant_id,
                payment_id=payment.id,
                ap_invoice_id=invoice_id if kind == "ap" else None,
                ar_invoice_id=invoice_id if kind == "ar" else None,
                amount=allocated,
                allocated_at=datetime.now(timezone.utc),
                created_by=created_by,
            )
        )
        invoice.balance_amount -= allocated
        invoice.status = "paid" if invoice.balance_amount == 0 else "partially_paid"
        remaining -= allocated
    await session.flush()
    return payment


async def list_ap_invoices(session: AsyncSession) -> list[ApInvoice]:
    return list((await session.execute(select(ApInvoice).order_by(ApInvoice.invoice_date.desc()))).scalars().all())


async def list_ar_invoices(session: AsyncSession) -> list[ArInvoice]:
    return list((await session.execute(select(ArInvoice).order_by(ArInvoice.invoice_date.desc()))).scalars().all())


async def list_payments(session: AsyncSession) -> list[Payment]:
    return list((await session.execute(select(Payment).order_by(Payment.paid_at.desc()))).scalars().all())
