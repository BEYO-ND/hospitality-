import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.schemas.pms_layout import (
    BuildingCreate, BuildingOut, BuildingUpdate,
    FacilityCreate, FacilityOut, FacilityUpdate,
    FloorCreate, FloorOut, FloorUpdate,
    LayoutOut, LayoutSave, LayoutVersionOut, PlannerBoardOut,
)
from app.services import pms_layout as service

router = APIRouter(prefix="/api/v1", tags=["pms-layout"])


def _b(row) -> BuildingOut:
    return BuildingOut(id=row.id, property_id=row.property_id, code=row.code, name=row.name, kind=row.kind, description=row.description, sort_order=row.sort_order, status=row.status, version=row.version)


def _f(row) -> FloorOut:
    return FloorOut(id=row.id, property_id=row.property_id, building_id=row.building_id, code=row.code, name=row.name, level=row.level, sort_order=row.sort_order, status=row.status, version=row.version)


def _fac(row) -> FacilityOut:
    return FacilityOut(id=row.id, property_id=row.property_id, building_id=row.building_id, floor_id=row.floor_id, code=row.code, name=row.name, kind=row.kind, status=row.status, description=row.description, version=row.version)


@router.get("/buildings", response_model=list[BuildingOut])
async def list_buildings(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID = Query(...),
) -> list[BuildingOut]:
    return [_b(r) for r in await service.list_buildings(session, property_id=property_id)]


@router.post("/buildings", response_model=BuildingOut, status_code=status.HTTP_201_CREATED)
async def create_building(
    payload: BuildingCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> BuildingOut:
    row = await service.create_building(session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    await session.commit()
    return _b(row)


@router.patch("/buildings/{building_id}", response_model=BuildingOut)
async def update_building(
    building_id: uuid.UUID,
    payload: BuildingUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> BuildingOut:
    row = await service.update_building(session, building_id=building_id, data=payload.model_dump(exclude_unset=True))
    await session.commit()
    return _b(row)


@router.get("/floors", response_model=list[FloorOut])
async def list_floors(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID = Query(...),
    building_id: uuid.UUID | None = Query(None),
) -> list[FloorOut]:
    return [_f(r) for r in await service.list_floors(session, property_id=property_id, building_id=building_id)]


@router.post("/floors", response_model=FloorOut, status_code=status.HTTP_201_CREATED)
async def create_floor(
    payload: FloorCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> FloorOut:
    row = await service.create_floor(session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    await session.commit()
    return _f(row)


@router.patch("/floors/{floor_id}", response_model=FloorOut)
async def update_floor(
    floor_id: uuid.UUID,
    payload: FloorUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> FloorOut:
    row = await service.update_floor(session, floor_id=floor_id, data=payload.model_dump(exclude_unset=True))
    await session.commit()
    return _f(row)


@router.get("/facilities", response_model=list[FacilityOut])
async def list_facilities(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID = Query(...),
    building_id: uuid.UUID | None = Query(None),
    floor_id: uuid.UUID | None = Query(None),
) -> list[FacilityOut]:
    return [_fac(r) for r in await service.list_facilities(session, property_id=property_id, building_id=building_id, floor_id=floor_id)]


@router.post("/facilities", response_model=FacilityOut, status_code=status.HTTP_201_CREATED)
async def create_facility(
    payload: FacilityCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> FacilityOut:
    row = await service.create_facility(session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    await session.commit()
    return _fac(row)


@router.patch("/facilities/{facility_id}", response_model=FacilityOut)
async def update_facility(
    facility_id: uuid.UUID,
    payload: FacilityUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> FacilityOut:
    row = await service.update_facility(session, facility_id=facility_id, data=payload.model_dump(exclude_unset=True))
    await session.commit()
    return _fac(row)


@router.get("/room-layouts", response_model=LayoutOut | None)
async def get_room_layout(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID = Query(...),
    scope_type: str = Query("floor"),
    building_id: uuid.UUID | None = Query(None),
    floor_id: uuid.UUID | None = Query(None),
) -> LayoutOut | None:
    layout = await service.get_layout(session, property_id=property_id, scope_type=scope_type, building_id=building_id, floor_id=floor_id)
    if layout is None:
        return None
    elements = await service.list_layout_elements(session, layout.id)
    return LayoutOut(
        id=layout.id, property_id=layout.property_id, building_id=layout.building_id, floor_id=layout.floor_id,
        scope_type=layout.scope_type, name=layout.name, status=layout.status, version_no=layout.version_no,
        canvas_width=layout.canvas_width, canvas_height=layout.canvas_height, grid_size=layout.grid_size,
        background=layout.background, published_at=layout.published_at,
        elements=[{
            "id": e.id, "element_type": e.element_type, "ref_type": e.ref_type, "ref_id": e.ref_id, "label": e.label,
            "x": float(e.x), "y": float(e.y), "width": float(e.width), "height": float(e.height),
            "rotation": float(e.rotation), "z_index": e.z_index, "shape": e.shape, "style": e.style, "points": e.points,
            "locked": e.locked, "visible": e.visible,
        } for e in elements],
    )


@router.put("/room-layouts", response_model=LayoutOut)
async def save_room_layout(
    payload: LayoutSave,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> LayoutOut:
    layout = await service.save_layout(session, tenant_id=principal.tenant_id, user_id=principal.user_id, payload=payload.model_dump())
    await session.commit()
    elements = await service.list_layout_elements(session, layout.id)
    return LayoutOut(
        id=layout.id, property_id=layout.property_id, building_id=layout.building_id, floor_id=layout.floor_id,
        scope_type=layout.scope_type, name=layout.name, status=layout.status, version_no=layout.version_no,
        canvas_width=layout.canvas_width, canvas_height=layout.canvas_height, grid_size=layout.grid_size,
        background=layout.background, published_at=layout.published_at,
        elements=[{
            "id": e.id, "element_type": e.element_type, "ref_type": e.ref_type, "ref_id": e.ref_id, "label": e.label,
            "x": float(e.x), "y": float(e.y), "width": float(e.width), "height": float(e.height),
            "rotation": float(e.rotation), "z_index": e.z_index, "shape": e.shape, "style": e.style, "points": e.points,
            "locked": e.locked, "visible": e.visible,
        } for e in elements],
    )


@router.get("/room-layouts/{layout_id}/versions", response_model=list[LayoutVersionOut])
async def list_layout_versions(
    layout_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[LayoutVersionOut]:
    await service.get_layout_by_id(session, layout_id)
    rows = await service.list_layout_versions(session, layout_id)
    return [LayoutVersionOut(id=r.id, version_no=r.version_no, status=r.status, note=r.note, created_at=r.created_at) for r in rows]


@router.post("/room-layouts/{layout_id}/versions/{version_no}/restore", response_model=LayoutOut)
async def restore_layout_version(
    layout_id: uuid.UUID,
    version_no: int,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.accommodation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> LayoutOut:
    layout = await service.restore_layout_version(session, layout_id=layout_id, version_no=version_no, user_id=principal.user_id)
    await session.commit()
    elements = await service.list_layout_elements(session, layout.id)
    return LayoutOut(
        id=layout.id, property_id=layout.property_id, building_id=layout.building_id, floor_id=layout.floor_id,
        scope_type=layout.scope_type, name=layout.name, status=layout.status, version_no=layout.version_no,
        canvas_width=layout.canvas_width, canvas_height=layout.canvas_height, grid_size=layout.grid_size,
        background=layout.background, published_at=layout.published_at,
        elements=[{
            "id": e.id, "element_type": e.element_type, "ref_type": e.ref_type, "ref_id": e.ref_id, "label": e.label,
            "x": float(e.x), "y": float(e.y), "width": float(e.width), "height": float(e.height),
            "rotation": float(e.rotation), "z_index": e.z_index, "shape": e.shape, "style": e.style, "points": e.points,
            "locked": e.locked, "visible": e.visible,
        } for e in elements],
    )


@router.get("/room-planner/board", response_model=PlannerBoardOut)
async def room_planner_board(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID = Query(...),
    date_from: date = Query(...),
    date_to: date = Query(...),
    building_id: uuid.UUID | None = Query(None),
    floor_id: uuid.UUID | None = Query(None),
) -> PlannerBoardOut:
    return await service.planner_board(session, property_id=property_id, date_from=date_from, date_to=date_to, building_id=building_id, floor_id=floor_id)
