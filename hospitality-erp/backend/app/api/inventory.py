"""Inventory movement and balance endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.inventory import StockBalance, StockMovement
from app.schemas.inventory import MovementCreate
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
