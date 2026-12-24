"""Read-only reporting endpoints over the R-18 projections."""
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.inventory import Item, Warehouse
from app.models.organization import Property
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
            select(
                OccupancyDaily,
                Property.code.label("property_code"),
                Property.name.label("property_name"),
            )
            .outerjoin(Property, Property.id == OccupancyDaily.property_id)
            .where(OccupancyDaily.stay_date.between(start_date, end_date))
            .order_by(OccupancyDaily.stay_date, OccupancyDaily.property_id)
        )
    ).all()
    return [
        {
            "property_id": str(r.OccupancyDaily.property_id),
            "property_code": r.property_code or "",
            "property_name": r.property_name or "",
            "stay_date": r.OccupancyDaily.stay_date.isoformat(),
            "rooms_occupied": r.OccupancyDaily.rooms_occupied,
        }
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
            select(
                RevenueDaily,
                Property.code.label("property_code"),
                Property.name.label("property_name"),
            )
            .outerjoin(Property, Property.id == RevenueDaily.property_id)
            .where(RevenueDaily.business_date.between(start_date, end_date))
            .order_by(RevenueDaily.business_date, RevenueDaily.line_type)
        )
    ).all()
    return [
        {
            "property_id": str(r.RevenueDaily.property_id),
            "property_code": r.property_code or "",
            "property_name": r.property_name or "",
            "business_date": r.RevenueDaily.business_date.isoformat(),
            "line_type": r.RevenueDaily.line_type,
            "amount": str(r.RevenueDaily.amount),
        }
        for r in rows
    ]


@router.get("/stock")
async def stock_report(
    principal: Annotated[TenantPrincipal, Depends(require_permission("reporting.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(
                StockValue,
                Item.code.label("item_code"),
                Item.name.label("item_name"),
                Warehouse.code.label("warehouse_code"),
                Warehouse.name.label("warehouse_name"),
            )
            .outerjoin(Item, Item.id == StockValue.item_id)
            .outerjoin(Warehouse, Warehouse.id == StockValue.warehouse_id)
            .order_by(Item.code)
        )
    ).all()
    return [
        {
            "item_id": str(r.StockValue.item_id),
            "item_code": r.item_code or "",
            "item_name": r.item_name or "",
            "warehouse_id": str(r.StockValue.warehouse_id),
            "warehouse_code": r.warehouse_code or "",
            "warehouse_name": r.warehouse_name or "",
            "quantity": str(r.StockValue.quantity),
            "value_amount": str(r.StockValue.value_amount),
        }
        for r in rows
    ]
