"""Point of Sale endpoints: terminals, shifts, sales, payments, refunds."""
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session_factory
from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.idempotency import IdempotentRoute
from app.models.identity import TenantMembership
from app.models.pos import PosPayment, PosReceipt, PosSale, PosSaleLine, PosShift, PosTerminal
from app.models.restaurant import MenuItem, MenuItemPrice
from app.models.tenancy import Tenant
from app.pagination import Page, pagination
from app.rate_limit import rate_limit
from app.schemas.auth import LoginResponse
from app.schemas.pos import (
    AdjustmentsApply,
    CashMovementCreate,
    DiscountApply,
    HoldSaleCreate,
    PaymentCreate,
    PosSessionCreate,
    RefundCreate,
    RefundDecision,
    ResumeSale,
    SaleCreate,
    SaleLineCreate,
    ShiftClose,
    ShiftOpen,
    TerminalCreate,
    VoidRequest,
)
from app.services import pos as service
from app.services.auth import authenticate, create_session
from app.services.tokens import (
    InvalidToken,
    create_access_token,
    create_pos_pairing_token,
    decode_pos_pairing_token,
)
from app.settings import get_settings
from app.tenant_context import tenant_session

router = APIRouter(prefix="/api/v1/pos", tags=["pos"], route_class=IdempotentRoute)


async def _run(operation):
    """Map service errors onto HTTP: unknown row 404, broken rule 409."""
    try:
        return await operation
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except service.PosError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


def _terminal(row: PosTerminal) -> dict:
    return {"id": str(row.id), "code": row.code, "name": row.name, "status": row.status}


def _shift(row: PosShift) -> dict:
    return {
        "id": str(row.id),
        "terminal_id": str(row.terminal_id),
        "status": row.status,
        "opening_float": str(row.opening_float),
        "expected_cash": str(row.expected_cash),
        "counted_cash": str(row.counted_cash) if row.counted_cash is not None else None,
        "cash_variance": str(row.cash_variance) if row.cash_variance is not None else None,
        "opened_at": row.opened_at.isoformat(),
        "closed_at": row.closed_at.isoformat() if row.closed_at else None,
    }


def _sale(row: PosSale) -> dict:
    return {
        "id": str(row.id),
        "sale_number": row.sale_number,
        "status": row.status,
        "sale_type": row.sale_type,
        "currency_code": row.currency_code,
        "subtotal_amount": str(row.subtotal_amount),
        "discount_amount": str(row.discount_amount),
        "tax_amount": str(row.tax_amount),
        "service_charge_amount": str(row.service_charge_amount),
        "tip_amount": str(row.tip_amount),
        "total_amount": str(row.total_amount),
        "held_at": row.held_at.isoformat() if row.held_at else None,
        "completed_at": row.completed_at.isoformat() if row.completed_at else None,
        "voided_at": row.voided_at.isoformat() if row.voided_at else None,
    }


def _line(row: PosSaleLine) -> dict:
    return {
        "id": str(row.id),
        "line_no": row.line_no,
        "description": row.description,
        "quantity": str(row.quantity),
        "unit_price": str(row.unit_price),
        "discount_amount": str(row.discount_amount),
        "tax_amount": str(row.tax_amount),
        "line_total": str(row.line_total),
        "status": row.status,
    }


def _payment(row: PosPayment) -> dict:
    return {
        "id": str(row.id),
        "payment_seq": row.payment_seq,
        "method": row.method,
        "amount": str(row.amount),
        "status": row.status,
        "paid_at": row.paid_at.isoformat(),
    }


@router.post("/terminals", status_code=status.HTTP_201_CREATED)
async def create_terminal(
    payload: TerminalCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.terminal.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_terminal(
            session,
            tenant_id=principal.tenant_id,
            created_by=principal.user_id,
            **payload.model_dump(),
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Terminal code or device key already exists")
    return _terminal(row)


@router.get("/terminals")
async def list_terminals(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    page: Annotated[Page, Depends(pagination(default_limit=500))],
) -> list[dict]:
    rows = (
        await session.execute(
            select(PosTerminal).order_by(PosTerminal.code, PosTerminal.id).limit(page.limit).offset(page.offset)
        )
    ).scalars().all()
    open_shifts = dict(
        (await session.execute(select(PosShift.terminal_id, PosShift.id).where(PosShift.status == "open"))).all()
    )
    return [
        {**_terminal(row), "open_shift_id": str(open_shifts[row.id]) if row.id in open_shifts else None}
        for row in rows
    ]


@router.post("/roles", status_code=status.HTTP_201_CREATED)
async def ensure_pos_roles(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.terminal.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    """Create or refresh the standard cashier/supervisor/manager roles."""
    return await service.ensure_standard_roles(
        session, tenant_id=principal.tenant_id, actor_id=principal.user_id
    )


@router.post("/terminals/{terminal_id}/pairing-token")
async def create_pairing_token(
    terminal_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.terminal.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    """Short-lived token that pairs a shared tablet with one terminal."""
    terminal = await session.get(PosTerminal, terminal_id)
    if terminal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Terminal not found")
    return {
        "pairing_token": create_pos_pairing_token(tenant_id=principal.tenant_id, terminal_id=terminal.id),
        "expires_in_minutes": 15,
    }


@router.post(
    "/sessions",
    response_model=LoginResponse,
    dependencies=[Depends(rate_limit("pos-session", 20))],
)
async def create_pos_session(payload: PosSessionCreate, request: Request) -> LoginResponse:
    """Cashier sign-in on a paired tablet: a short-lived session per seller."""
    try:
        claims = decode_pos_pairing_token(payload.pairing_token)
    except InvalidToken:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired pairing token")
    tenant_id = uuid.UUID(claims["tid"])
    terminal_id = uuid.UUID(claims["term"])

    async with get_session_factory()() as session:
        user = await authenticate(session, email=payload.email, password=payload.password)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        tenant = await session.get(Tenant, tenant_id)
        if tenant is None or tenant.status in ("suspended", "cancelled"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tenant is not active")
        await session.commit()

    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    async with tenant_session(tenant_id) as session:
        terminal = await session.get(PosTerminal, terminal_id)
        if terminal is None or terminal.status != "active":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Terminal is not active")
        membership_id = (
            await session.execute(
                select(TenantMembership.id).where(
                    TenantMembership.user_id == user.id,
                    TenantMembership.tenant_id == tenant_id,
                    TenantMembership.status == "active",
                )
            )
        ).scalar_one_or_none()
        if membership_id is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No active membership in this tenant")
        row, refresh_token = await create_session(
            session,
            tenant_id=tenant_id,
            membership_id=membership_id,
            user_id=user.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        # Shared tablets get a short session, not the long default one.
        row.expires_at = datetime.now(timezone.utc) + timedelta(minutes=get_settings().pos_session_ttl_minutes)
        access_token, jti = create_access_token(
            user_id=user.id, tenant_id=tenant_id, membership_id=membership_id, session_id=row.id
        )
        row.access_token_jti = jti
        await session.flush()

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=get_settings().access_token_minutes * 60,
        tenant_id=tenant_id,
        membership_id=membership_id,
    )


@router.get("/products")
async def list_products(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    page: Annotated[Page, Depends(pagination(default_limit=500))],
) -> list[dict]:
    """Sellable menu items with their current price (for the product grid)."""
    items = (
        await session.execute(
            select(MenuItem)
            .where(MenuItem.status == "active")
            .order_by(MenuItem.name, MenuItem.id)
            .limit(page.limit)
            .offset(page.offset)
        )
    ).scalars().all()
    today = date.today()
    prices = (
        await session.execute(
            select(MenuItemPrice.menu_item_id, MenuItemPrice.amount)
            .where(
                MenuItemPrice.effective_from <= today,
                or_(MenuItemPrice.effective_to.is_(None), MenuItemPrice.effective_to >= today),
            )
            .order_by(MenuItemPrice.menu_item_id, MenuItemPrice.effective_from)
        )
    ).all()
    price_map = {row[0]: row[1] for row in prices}
    return [
        {
            "id": str(item.id),
            "code": item.code,
            "name": item.name,
            "item_type": item.item_type,
            "price": str(price_map.get(item.id, "0")),
            "inventory_item_id": str(item.inventory_item_id) if item.inventory_item_id else None,
        }
        for item in items
    ]


@router.post("/terminals/{terminal_id}/shifts", status_code=status.HTTP_201_CREATED)
async def open_shift(
    terminal_id: uuid.UUID,
    payload: ShiftOpen,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.shift.open"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.open_shift(
            session, terminal_id=terminal_id, opened_by=principal.user_id, opening_float=payload.opening_float
        )
    )
    return _shift(row)


@router.post("/shifts/{shift_id}/close")
async def close_shift(
    shift_id: uuid.UUID,
    payload: ShiftClose,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.shift.close"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.close_shift(
            session, shift_id=shift_id, closed_by=principal.user_id, counted_cash=payload.counted_cash
        )
    )
    return _shift(row)


@router.get("/shifts/{shift_id}")
async def get_shift(
    shift_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    return await _run(service.shift_summary(session, shift_id))


@router.post("/shifts/{shift_id}/cash-movements", status_code=status.HTTP_201_CREATED)
async def record_cash_movement(
    shift_id: uuid.UUID,
    payload: CashMovementCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.shift.close"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.record_cash_movement(
            session, shift_id=shift_id, created_by=principal.user_id, **payload.model_dump()
        )
    )
    return {"id": str(row.id), "movement_type": row.movement_type, "amount": str(row.amount)}


@router.get("/shifts/{shift_id}/report")
async def get_shift_report(
    shift_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    kind: Annotated[str, Query(pattern="^(x|z)$")] = "x",
) -> dict:
    """X (interim) or Z (end of shift) report for the drawer."""
    return await _run(service.shift_report(session, shift_id, kind=kind))


@router.post("/sales", status_code=status.HTTP_201_CREATED)
async def open_sale(
    payload: SaleCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.open_sale(session, created_by=principal.user_id, **payload.model_dump())
    )
    return _sale(row)


@router.get("/sales/{sale_id}")
async def get_sale(
    sale_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    sale = await session.get(PosSale, sale_id)
    if sale is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sale not found")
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
    receipt = (
        await session.execute(select(PosReceipt).where(PosReceipt.sale_id == sale_id))
    ).scalars().first()
    return {
        **_sale(sale),
        "receipt_id": str(receipt.id) if receipt else None,
        "lines": [_line(row) for row in lines],
        "payments": [_payment(row) for row in payments],
    }


@router.get("/sales")
async def list_sales(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    page: Annotated[Page, Depends(pagination())],
    terminal_id: uuid.UUID | None = None,
) -> list[dict]:
    rows = await service.list_sales(
        session, terminal_id=terminal_id, limit=page.limit, offset=page.offset
    )
    receipts = dict((await session.execute(select(PosReceipt.sale_id, PosReceipt.id))).all())
    return [
        {
            "id": str(row.id),
            "sale_number": row.sale_number,
            "status": row.status,
            "total_amount": str(row.total_amount),
            "created_at": row.created_at.isoformat(),
            "receipt_id": str(receipts[row.id]) if row.id in receipts else None,
        }
        for row in rows
    ]


@router.get("/held-sales")
async def list_held_sales(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    terminal_id: uuid.UUID | None = None,
) -> list[dict]:
    return await service.list_held_sales(session, terminal_id=terminal_id)


@router.post("/sales/{sale_id}/hold", status_code=status.HTTP_201_CREATED)
async def hold_sale(
    sale_id: uuid.UUID,
    payload: HoldSaleCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.hold_sale(
            session, sale_id=sale_id, label=payload.label, held_by=principal.user_id, note=payload.note
        )
    )
    return {"held_sale_id": str(row.id), "label": row.label}


@router.post("/held-sales/{held_sale_id}/resume")
async def resume_sale(
    held_sale_id: uuid.UUID,
    payload: ResumeSale,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    sale = await _run(
        service.resume_sale(
            session,
            held_sale_id=held_sale_id,
            terminal_id=payload.terminal_id,
            shift_id=payload.shift_id,
        )
    )
    return _sale(sale)


@router.get("/sales/{sale_id}/receipt")
async def get_receipt(
    sale_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    return await _run(service.receipt_payload(session, sale_id))


@router.post("/receipts/{receipt_id}/reprint")
async def reprint_receipt(
    receipt_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    """Count a reprint and return the receipt payload."""
    return await _run(service.reprint_receipt(session, receipt_id))


@router.post("/sales/{sale_id}/lines", status_code=status.HTTP_201_CREATED)
async def add_line(
    sale_id: uuid.UUID,
    payload: SaleLineCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(service.add_line(session, sale_id=sale_id, **payload.model_dump()))
    return _line(row)


@router.get("/config")
async def pos_config(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
) -> dict:
    """Distribution settings the POS screen shows to cashiers."""
    settings = get_settings()
    return {
        "tip_distribution": settings.pos_tip_distribution,
        "service_charge_distribution": settings.pos_service_charge_distribution,
    }


@router.post("/sales/{sale_id}/adjustments")
async def apply_adjustments(
    sale_id: uuid.UUID,
    payload: AdjustmentsApply,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.apply_adjustments(session, sale_id=sale_id, **payload.model_dump(exclude_none=True))
    )
    return _sale(row)


@router.post("/sales/{sale_id}/discount")
async def apply_discount(
    sale_id: uuid.UUID,
    payload: DiscountApply,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.discount.apply"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.apply_discount(
            session, sale_id=sale_id, discount_amount=payload.discount_amount, created_by=principal.user_id
        )
    )
    return _sale(row)


@router.post("/sales/{sale_id}/payments", status_code=status.HTTP_201_CREATED)
async def take_payment(
    sale_id: uuid.UUID,
    payload: PaymentCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.payment.take"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.take_payment(session, sale_id=sale_id, created_by=principal.user_id, **payload.model_dump())
    )
    return _payment(row)


@router.post("/sales/{sale_id}/void")
async def void_sale(
    sale_id: uuid.UUID,
    payload: VoidRequest,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.void"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.void_sale(session, sale_id=sale_id, voided_by=principal.user_id, reason=payload.reason)
    )
    return _sale(row)


@router.post("/sales/{sale_id}/refunds", status_code=status.HTTP_201_CREATED)
async def create_refund(
    sale_id: uuid.UUID,
    payload: RefundCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.refund.request"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.create_refund(session, sale_id=sale_id, created_by=principal.user_id, **payload.model_dump())
    )
    return {"id": str(row.id), "status": row.status, "amount": str(row.amount)}


@router.get("/refunds")
async def list_refunds(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.sale.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    status_value: str | None = Query(default=None, alias="status"),
) -> list[dict]:
    return await service.list_refunds(session, status_value=status_value)


@router.post("/refunds/{refund_id}/decide")
async def decide_refund(
    refund_id: uuid.UUID,
    payload: RefundDecision,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pos.refund.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await _run(
        service.decide_refund(session, refund_id=refund_id, approved_by=principal.user_id, approve=payload.approve)
    )
    return {"id": str(row.id), "status": row.status, "amount": str(row.amount)}
