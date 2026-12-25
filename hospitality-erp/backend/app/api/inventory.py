"""Inventory movement and balance endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.idempotency import IdempotentRoute
from app.models.inventory import (
    Batch,
    Category,
    Item,
    Location,
    ReorderRule,
    StockBalance,
    StockCount,
    StockCountLine,
    StockMovement,
    Uom,
    UomConversion,
    Warehouse,
)
from app.schemas.inventory import (
    BatchCreate,
    ItemCreate,
    LocationCreate,
    MovementCreate,
    ReorderRuleCreate,
    StockCountCreate,
    StockCountLines,
    UomConversionCreate,
    UomCreate,
    WarehouseCreate,
)
from app.services import inventory as service

router = APIRouter(prefix="/api/v1", tags=["inventory"], route_class=IdempotentRoute)

ALLOWED_TYPES = {"receipt", "issue", "consumption", "adjustment"}


@router.get("/stock-balances")
async def list_balances(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.balance.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    stmt = (
        select(
            StockBalance,
            Item.code.label("item_code"),
            Item.name.label("item_name"),
            Warehouse.code.label("warehouse_code"),
            Warehouse.name.label("warehouse_name"),
        )
        .outerjoin(Item, Item.id == StockBalance.item_id)
        .outerjoin(Warehouse, Warehouse.id == StockBalance.warehouse_id)
        .order_by(Item.code, Warehouse.code)
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "item_id": str(row.StockBalance.item_id),
            "warehouse_id": str(row.StockBalance.warehouse_id),
            "item_code": row.item_code or "",
            "item_name": row.item_name or "",
            "warehouse_code": row.warehouse_code or "",
            "warehouse_name": row.warehouse_name or "",
            "quantity": str(row.StockBalance.quantity),
            "average_cost": str(row.StockBalance.average_cost),
        }
        for row in rows
    ]


@router.get("/stock-movements")
async def list_movements(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.movement.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    stmt = (
        select(
            StockMovement,
            Item.code.label("item_code"),
            Item.name.label("item_name"),
            Warehouse.name.label("warehouse_name"),
        )
        .outerjoin(Item, Item.id == StockMovement.item_id)
        .outerjoin(Warehouse, Warehouse.id == StockMovement.warehouse_id)
        .order_by(StockMovement.posted_at.desc())
        .limit(100)
    )
    rows = (await session.execute(stmt)).all()
    return [
        {
            "id": str(row.StockMovement.id),
            "movement_type": row.StockMovement.movement_type,
            "quantity": str(row.StockMovement.quantity),
            "unit_cost": str(row.StockMovement.unit_cost),
            "item_id": str(row.StockMovement.item_id),
            "item_code": row.item_code or "",
            "item_name": row.item_name or "",
            "warehouse_name": row.warehouse_name or "",
            "posted_at": row.StockMovement.posted_at.isoformat(),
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


@router.get("/uoms")
async def list_uoms(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.uom.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Uom).order_by(Uom.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "dimension": r.dimension} for r in rows]


@router.post("/uoms", status_code=status.HTTP_201_CREATED)
async def create_uom(
    payload: UomCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.uom.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = Uom(tenant_id=principal.tenant_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate UoM code")
    return {"id": str(row.id), "code": row.code}


@router.get("/categories")
async def list_categories(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.category.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Category).order_by(Category.code))).scalars().all()
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "status": r.status}
        for r in rows
        if r.status == "active"
    ]


@router.get("/items")
async def list_items(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.item.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Item).order_by(Item.code))).scalars().all()
    return [
        {
            "id": str(r.id),
            "code": r.code,
            "name": r.name,
            "status": r.status,
            "property_id": str(r.property_id) if r.property_id else None,
            "base_uom_id": str(r.base_uom_id),
        }
        for r in rows
    ]


@router.post("/items", status_code=status.HTTP_201_CREATED)
async def create_item(
    payload: ItemCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.item.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = Item(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate item code or invalid reference")
    return {"id": str(row.id), "code": row.code}


@router.get("/warehouses")
async def list_warehouses(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.warehouse.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Warehouse).order_by(Warehouse.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "warehouse_type": r.warehouse_type} for r in rows]


@router.post("/warehouses", status_code=status.HTTP_201_CREATED)
async def create_warehouse(
    payload: WarehouseCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.warehouse.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = Warehouse(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate warehouse code or invalid property")
    return {"id": str(row.id), "code": row.code}


@router.get("/warehouses/{warehouse_id}/locations")
async def list_locations(
    warehouse_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.location.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(Location).where(Location.warehouse_id == warehouse_id).order_by(Location.code))
    ).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name} for r in rows]


@router.post("/warehouses/{warehouse_id}/locations", status_code=status.HTTP_201_CREATED)
async def create_location(
    warehouse_id: uuid.UUID,
    payload: LocationCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.location.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    warehouse = await session.get(Warehouse, warehouse_id)
    if warehouse is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found")
    row = Location(
        tenant_id=principal.tenant_id,
        property_id=warehouse.property_id,
        warehouse_id=warehouse.id,
        code=payload.code,
        name=payload.name,
    )
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate location code")
    return {"id": str(row.id), "code": row.code}


@router.get("/reorder-rules")
async def list_reorder_rules(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.reorder.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(ReorderRule).order_by(ReorderRule.created_at.desc()))).scalars().all()
    return [
        {
            "id": str(r.id),
            "item_id": str(r.item_id),
            "property_id": str(r.property_id) if r.property_id else None,
            "warehouse_id": str(r.warehouse_id) if r.warehouse_id else None,
            "reorder_level": str(r.reorder_level),
            "reorder_quantity": str(r.reorder_quantity),
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/reorder-rules", status_code=status.HTTP_201_CREATED)
async def create_reorder_rule(
    payload: ReorderRuleCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.reorder.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = ReorderRule(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid item, property or warehouse")
    return {"id": str(row.id), "item_id": str(row.item_id)}


@router.get("/batches")
async def list_batches(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.batch.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Batch).order_by(Batch.batch_number))).scalars().all()
    return [
        {
            "id": str(r.id),
            "item_id": str(r.item_id),
            "batch_number": r.batch_number,
            "expiry_date": r.expiry_date.isoformat() if r.expiry_date else None,
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/batches", status_code=status.HTTP_201_CREATED)
async def create_batch(
    payload: BatchCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.batch.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = Batch(tenant_id=principal.tenant_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate batch number or invalid reference")
    return {"id": str(row.id), "batch_number": row.batch_number}


@router.get("/uom-conversions")
async def list_uom_conversions(
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.uom.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(UomConversion).order_by(UomConversion.effective_from.desc()))).scalars().all()
    return [
        {
            "id": str(r.id),
            "from_uom_id": str(r.from_uom_id),
            "to_uom_id": str(r.to_uom_id),
            "factor": str(r.factor),
            "effective_from": r.effective_from.isoformat(),
        }
        for r in rows
    ]


@router.post("/uom-conversions", status_code=status.HTTP_201_CREATED)
async def create_uom_conversion(
    payload: UomConversionCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("inventory.uom.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    if payload.from_uom_id == payload.to_uom_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="UoMs must differ")
    row = UomConversion(tenant_id=principal.tenant_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate conversion or invalid UoM")
    return {"id": str(row.id), "factor": str(row.factor)}
