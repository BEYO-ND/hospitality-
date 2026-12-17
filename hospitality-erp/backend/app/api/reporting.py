"""Read-only reporting endpoints over the R-18 projections."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.reporting import OccupancyDaily, RevenueDaily, StockValue

router = APIRouter(prefix="/api/v1/reports", tags=["reporting"])


@router.get("/occupancy")
async def occupancy_report(
    start_date: date,
    end_date: date,
    principal: Annotated[TenantPrincipal, Depends(require_permission("reporting.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(OccupancyDaily)
            .where(OccupancyDaily.stay_date.between(start_date, end_date))
            .order_by(OccupancyDaily.stay_date, OccupancyDaily.property_id)
        )
    ).scalars().all()
    return [
        {"property_id": str(r.property_id), "stay_date": r.stay_date.isoformat(), "rooms_occupied": r.rooms_occupied}
        for r in rows
    ]


@router.get("/revenue")
async def revenue_report(
    start_date: date,
    end_date: date,
    principal: Annotated[TenantPrincipal, Depends(require_permission("reporting.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(RevenueDaily)
            .where(RevenueDaily.business_date.between(start_date, end_date))
            .order_by(RevenueDaily.business_date, RevenueDaily.line_type)
        )
    ).scalars().all()
    return [
        {
            "property_id": str(r.property_id),
            "business_date": r.business_date.isoformat(),
            "line_type": r.line_type,
            "amount": str(r.amount),
        }
        for r in rows
    ]


@router.get("/stock")
async def stock_report(
    principal: Annotated[TenantPrincipal, Depends(require_permission("reporting.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(StockValue).order_by(StockValue.item_id))).scalars().all()
    return [
        {
            "item_id": str(r.item_id),
            "warehouse_id": str(r.warehouse_id),
            "quantity": str(r.quantity),
            "value_amount": str(r.value_amount),
        }
        for r in rows
    ]
