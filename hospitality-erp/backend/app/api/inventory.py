"""Inventory movement and balance endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.inventory import StockBalance, StockCount, StockCountLine, StockMovement
from app.schemas.inventory import CountLineCreate, MovementCreate, StockCountCreate, StockCountLines
from app.services import inventory as service

router = APIRouter(prefix="/api/v1", tags=["inventory"])

ALLOWED_TYPES = {"receipt", "issue", "consumption", "adjustment"}


@router.get("/stock-balances")
async def list_balances(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.balance.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(StockBalance).order_by(StockBalance.item_id))).scalars().all()
    return [
        {
            "item_id": str(row.item_id),
            "warehouse_id": str(row.warehouse_id),
            "quantity": str(row.quantity),
            "average_cost": str(row.average_cost),
        }
        for row in rows
    ]


@router.get("/stock-movements")
async def list_movements(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.movement.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(StockMovement).order_by(StockMovement.posted_at.desc()).limit(100))
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "movement_type": row.movement_type,
            "quantity": str(row.quantity),
            "unit_cost": str(row.unit_cost),
        }
        for row in rows
    ]


@router.post("/stock-movements", status_code=status.HTTP_201_CREATED)
async def post_movement(
    payload: MovementCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.movement.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    if payload.movement_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported movement type")
    try:
        movement = await service.post_movement(
            session,
            tenant_id=principal.tenant_id,
            created_by=principal.user_id,
            **payload.model_dump(),
        )
    except service.InsufficientStock as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except service.InventoryError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid reference")
    return {"id": str(movement.id), "quantity": str(movement.quantity), "unit_cost": str(movement.unit_cost)}


@router.post("/stock-counts", status_code=status.HTTP_201_CREATED)
async def create_stock_count(
    payload: StockCountCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.count.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        count = await service.create_count(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate count number or invalid reference")
    return {"id": str(count.id), "status": count.status}


@router.get("/stock-counts/{count_id}")
async def get_stock_count(
    count_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.count.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    count = await session.get(StockCount, count_id)
    if count is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stock count not found")
    lines = (
        await session.execute(select(StockCountLine).where(StockCountLine.stock_count_id == count_id))
    ).scalars().all()
    return {
        "id": str(count.id),
        "status": count.status,
        "lines": [
            {
                "item_id": str(line.item_id),
                "system_quantity": str(line.system_quantity),
                "counted_quantity": str(line.counted_quantity),
                "variance_quantity": str(line.variance_quantity),
                "adjustment_movement_id": str(line.adjustment_movement_id) if line.adjustment_movement_id else None,
            }
            for line in lines
        ],
    }


@router.post("/stock-counts/{count_id}/lines", status_code=status.HTTP_201_CREATED)
async def record_stock_count_lines(
    count_id: uuid.UUID,
    payload: StockCountLines,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.count.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        lines = await service.record_count_lines(
            session, count_id=count_id, lines=[line.model_dump() for line in payload.lines]
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stock count not found")
    except service.InventoryError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"recorded": len(lines), "variance": str(sum((line.variance_quantity for line in lines), start=0))}


@router.post("/stock-counts/{count_id}/post")
async def post_stock_count(
    count_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.count.post"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        count = await service.post_count(session, count_id=count_id, posted_by=principal.user_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stock count not found")
    except service.InventoryError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(count.id), "status": count.status, "posted_at": count.posted_at.isoformat() if count.posted_at else None}
