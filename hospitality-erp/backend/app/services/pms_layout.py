import uuid
from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.operations import HousekeepingTask, MaintenanceRequest, RoomStatus
from app.models.organization import Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_layout import Building, Floor, HotelFacility, RoomLayout, RoomLayoutElement, RoomLayoutVersion
from app.models.pms_reservation import Reservation
from app.models.guests import GuestProfile


def _404(msg: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=msg)


async def _ensure_property(session: AsyncSession, property_id: uuid.UUID) -> Property:
    row = await session.get(Property, property_id)
    if row is None:
        raise _404("Property not found")
    return row


async def list_buildings(session: AsyncSession, *, property_id: uuid.UUID) -> list[Building]:
    await _ensure_property(session, property_id)
    res = await session.execute(select(Building).where(Building.property_id == property_id).order_by(Building.sort_order, Building.name))
    return list(res.scalars().all())


async def create_building(session: AsyncSession, *, tenant_id: uuid.UUID, created_by: uuid.UUID, **data) -> Building:
    await _ensure_property(session, data["property_id"])
    row = Building(tenant_id=tenant_id, created_by=created_by, **data)
    session.add(row)
    await session.flush()
    return row


async def update_building(session: AsyncSession, *, building_id: uuid.UUID, data: dict) -> Building:
    row = await session.get(Building, building_id)
    if row is None:
        raise _404("Building not found")
    version = data.pop("version", None)
    if version is not None and row.version != version:
        raise HTTPException(status_code=409, detail="Building was updated by another user")
    for k, v in data.items():
        if v is not None:
            setattr(row, k, v)
    await session.flush()
    return row


async def list_floors(session: AsyncSession, *, property_id: uuid.UUID, building_id: uuid.UUID | None = None) -> list[Floor]:
    await _ensure_property(session, property_id)
    stmt = select(Floor).where(Floor.property_id == property_id)
    if building_id:
        stmt = stmt.where(Floor.building_id == building_id)
    stmt = stmt.order_by(Floor.sort_order, Floor.level, Floor.name)
    return list((await session.execute(stmt)).scalars().all())


async def create_floor(session: AsyncSession, *, tenant_id: uuid.UUID, created_by: uuid.UUID, **data) -> Floor:
    await _ensure_property(session, data["property_id"])
    b = await session.get(Building, data["building_id"])
    if b is None or b.property_id != data["property_id"]:
        raise _404("Building not found")
    row = Floor(tenant_id=tenant_id, created_by=created_by, **data)
    session.add(row)
    await session.flush()
    return row


async def update_floor(session: AsyncSession, *, floor_id: uuid.UUID, data: dict) -> Floor:
    row = await session.get(Floor, floor_id)
    if row is None:
        raise _404("Floor not found")
    version = data.pop("version", None)
    if version is not None and row.version != version:
        raise HTTPException(status_code=409, detail="Floor was updated by another user")
    if "building_id" in data and data["building_id"] is not None:
        b = await session.get(Building, data["building_id"])
        if b is None or b.property_id != row.property_id:
            raise HTTPException(status_code=400, detail="Building does not belong to this property")
    for k, v in data.items():
        if v is not None:
            setattr(row, k, v)
    await session.flush()
    return row


async def list_facilities(session: AsyncSession, *, property_id: uuid.UUID, building_id: uuid.UUID | None = None, floor_id: uuid.UUID | None = None) -> list[HotelFacility]:
    await _ensure_property(session, property_id)
    stmt = select(HotelFacility).where(HotelFacility.property_id == property_id)
    if building_id:
        stmt = stmt.where(HotelFacility.building_id == building_id)
    if floor_id:
        stmt = stmt.where(HotelFacility.floor_id == floor_id)
    stmt = stmt.order_by(HotelFacility.kind, HotelFacility.name)
    return list((await session.execute(stmt)).scalars().all())


async def create_facility(session: AsyncSession, *, tenant_id: uuid.UUID, created_by: uuid.UUID, **data) -> HotelFacility:
    await _ensure_property(session, data["property_id"])
    if data.get("building_id"):
        b = await session.get(Building, data["building_id"])
        if b is None or b.property_id != data["property_id"]:
            raise HTTPException(status_code=400, detail="Building does not belong to this property")
    if data.get("floor_id"):
        f = await session.get(Floor, data["floor_id"])
        if f is None or f.property_id != data["property_id"]:
            raise HTTPException(status_code=400, detail="Floor does not belong to this property")
        if data.get("building_id") and f.building_id != data["building_id"]:
            raise HTTPException(status_code=400, detail="Floor does not belong to the selected building")
    row = HotelFacility(tenant_id=tenant_id, created_by=created_by, **data)
    session.add(row)
    await session.flush()
    return row


async def update_facility(session: AsyncSession, *, facility_id: uuid.UUID, data: dict) -> HotelFacility:
    row = await session.get(HotelFacility, facility_id)
    if row is None:
        raise _404("Facility not found")
    version = data.pop("version", None)
    if version is not None and row.version != version:
        raise HTTPException(status_code=409, detail="Facility was updated by another user")
    if "building_id" in data and data["building_id"] is not None:
        b = await session.get(Building, data["building_id"])
        if b is None or b.property_id != row.property_id:
            raise HTTPException(status_code=400, detail="Building does not belong to this property")
    if "floor_id" in data and data["floor_id"] is not None:
        f = await session.get(Floor, data["floor_id"])
        if f is None or f.property_id != row.property_id:
            raise HTTPException(status_code=400, detail="Floor does not belong to this property")
        building_id = data.get("building_id", row.building_id)
        if building_id and f.building_id != building_id:
            raise HTTPException(status_code=400, detail="Floor does not belong to the selected building")
    for k, v in data.items():
        setattr(row, k, v)  # allow nulling building/floor
    await session.flush()
    return row


def _layout_scope_filter(stmt, *, property_id: uuid.UUID, scope_type: str, building_id: uuid.UUID | None, floor_id: uuid.UUID | None):
    stmt = stmt.where(RoomLayout.property_id == property_id, RoomLayout.scope_type == scope_type)
    if scope_type == "building":
        stmt = stmt.where(RoomLayout.building_id == building_id)
    elif scope_type == "floor":
        stmt = stmt.where(RoomLayout.floor_id == floor_id)
    return stmt


async def get_layout(session: AsyncSession, *, property_id: uuid.UUID, scope_type: str, building_id: uuid.UUID | None, floor_id: uuid.UUID | None) -> RoomLayout | None:
    stmt = select(RoomLayout).where(RoomLayout.status != "archived")
    stmt = _layout_scope_filter(stmt, property_id=property_id, scope_type=scope_type, building_id=building_id, floor_id=floor_id)
    stmt = stmt.order_by(RoomLayout.updated_at.desc())
    return (await session.execute(stmt)).scalars().first()


async def get_layout_by_id(session: AsyncSession, layout_id: uuid.UUID) -> RoomLayout:
    row = await session.get(RoomLayout, layout_id)
    if row is None:
        raise _404("Layout not found")
    return row


async def list_layout_elements(session: AsyncSession, layout_id: uuid.UUID) -> list[RoomLayoutElement]:
    res = await session.execute(select(RoomLayoutElement).where(RoomLayoutElement.layout_id == layout_id).order_by(RoomLayoutElement.z_index, RoomLayoutElement.created_at))
    return list(res.scalars().all())


async def list_layout_versions(session: AsyncSession, layout_id: uuid.UUID) -> list[RoomLayoutVersion]:
    res = await session.execute(select(RoomLayoutVersion).where(RoomLayoutVersion.layout_id == layout_id).order_by(RoomLayoutVersion.version_no.desc()))
    return list(res.scalars().all())


async def save_layout(session: AsyncSession, *, tenant_id: uuid.UUID, user_id: uuid.UUID, payload: dict) -> RoomLayout:
    await _ensure_property(session, payload["property_id"])
    layout = await get_layout(
        session,
        property_id=payload["property_id"],
        scope_type=payload["scope_type"],
        building_id=payload.get("building_id"),
        floor_id=payload.get("floor_id"),
    )
    now = datetime.now(timezone.utc)
    if layout is None:
        layout = RoomLayout(
            tenant_id=tenant_id,
            property_id=payload["property_id"],
            building_id=payload.get("building_id"),
            floor_id=payload.get("floor_id"),
            scope_type=payload["scope_type"],
            name=payload["name"],
            status=payload.get("status", "draft"),
            canvas_width=payload.get("canvas_width", 1600),
            canvas_height=payload.get("canvas_height", 900),
            grid_size=payload.get("grid_size", 10),
            background=payload.get("background"),
            created_by=user_id,
        )
        session.add(layout)
        await session.flush()
    else:
        layout.name = payload["name"]
        layout.status = payload.get("status", layout.status)
        layout.canvas_width = payload.get("canvas_width", layout.canvas_width)
        layout.canvas_height = payload.get("canvas_height", layout.canvas_height)
        layout.grid_size = payload.get("grid_size", layout.grid_size)
        layout.background = payload.get("background")
        layout.updated_at = now
        layout.version_no = (layout.version_no or 1) + 1
        await session.execute(delete(RoomLayoutElement).where(RoomLayoutElement.layout_id == layout.id))

    if payload.get("status") == "published":
        layout.published_at = now

    elements = payload.get("elements", [])
    # validate building/floor scope
    if payload.get("building_id"):
        b = await session.get(Building, payload["building_id"])
        if b is None or b.property_id != payload["property_id"]:
            raise HTTPException(status_code=400, detail="Building does not belong to this property")
    if payload.get("floor_id"):
        f = await session.get(Floor, payload["floor_id"])
        if f is None or f.property_id != payload["property_id"]:
            raise HTTPException(status_code=400, detail="Floor does not belong to this property")
        if payload.get("building_id") and f.building_id != payload["building_id"]:
            raise HTTPException(status_code=400, detail="Floor does not belong to the selected building")
    # prevent duplicate physical room placement in same layout
    seen_rooms: set[uuid.UUID] = set()
    for el in elements:
        ref_type = el.get("ref_type", "none")
        ref_id = el.get("ref_id")
        if ref_type == "room" and ref_id:
            if ref_id in seen_rooms:
                raise HTTPException(status_code=409, detail="The same room cannot be placed twice in one layout")
            seen_rooms.add(ref_id)
    # validate referenced entities belong to property
    room_ref_ids = {el.get("ref_id") for el in elements if el.get("ref_type") == "room" and el.get("ref_id")}
    if room_ref_ids:
        found = set((await session.execute(select(AccommodationUnit.id).where(AccommodationUnit.property_id == payload["property_id"], AccommodationUnit.id.in_(room_ref_ids)))).scalars().all())
        if room_ref_ids - found:
            raise HTTPException(status_code=400, detail="One or more rooms do not belong to this property")
    facility_ref_ids = {el.get("ref_id") for el in elements if el.get("ref_type") == "facility" and el.get("ref_id")}
    if facility_ref_ids:
        found = set((await session.execute(select(HotelFacility.id).where(HotelFacility.property_id == payload["property_id"], HotelFacility.id.in_(facility_ref_ids)))).scalars().all())
        if facility_ref_ids - found:
            raise HTTPException(status_code=400, detail="One or more facilities do not belong to this property")
    for el in elements:
        session.add(RoomLayoutElement(tenant_id=tenant_id, layout_id=layout.id, **el))
    await session.flush()

    # snapshot version
    snapshot = {
        "layout": {
            "name": layout.name,
            "status": layout.status,
            "canvas_width": layout.canvas_width,
            "canvas_height": layout.canvas_height,
            "grid_size": layout.grid_size,
            "background": layout.background,
        },
        "elements": elements,
    }
    session.add(RoomLayoutVersion(tenant_id=tenant_id, layout_id=layout.id, version_no=layout.version_no, status=layout.status, snapshot=snapshot, note=payload.get("note"), created_by=user_id))
    await session.flush()
    return layout


async def restore_layout_version(session: AsyncSession, *, layout_id: uuid.UUID, version_no: int, user_id: uuid.UUID) -> RoomLayout:
    layout = await get_layout_by_id(session, layout_id)
    ver = (await session.execute(select(RoomLayoutVersion).where(RoomLayoutVersion.layout_id == layout_id, RoomLayoutVersion.version_no == version_no))).scalar_one_or_none()
    if ver is None:
        raise _404("Layout version not found")
    snap = ver.snapshot or {}
    l = snap.get("layout", {})
    elements = snap.get("elements", [])
    payload = {
        "property_id": layout.property_id,
        "building_id": layout.building_id,
        "floor_id": layout.floor_id,
        "scope_type": layout.scope_type,
        "name": l.get("name", layout.name),
        "status": "draft",
        "canvas_width": l.get("canvas_width", layout.canvas_width),
        "canvas_height": l.get("canvas_height", layout.canvas_height),
        "grid_size": l.get("grid_size", layout.grid_size),
        "background": l.get("background"),
        "elements": elements,
        "note": f"Restored from version {version_no}",
    }
    # reuse save_layout logic by calling internal; easier to inline minimal restore
    layout.name = payload["name"]
    layout.status = "draft"
    layout.canvas_width = payload["canvas_width"]
    layout.canvas_height = payload["canvas_height"]
    layout.grid_size = payload["grid_size"]
    layout.background = payload["background"]
    layout.version_no = (layout.version_no or 1) + 1
    await session.execute(delete(RoomLayoutElement).where(RoomLayoutElement.layout_id == layout.id))
    for el in elements:
        el = {k: v for k, v in el.items() if k in {"element_type","ref_type","ref_id","label","x","y","width","height","rotation","z_index","shape","style","points","locked","visible"}}
        session.add(RoomLayoutElement(tenant_id=layout.tenant_id, layout_id=layout.id, **el))
    session.add(RoomLayoutVersion(tenant_id=layout.tenant_id, layout_id=layout.id, version_no=layout.version_no, status="draft", snapshot=snap, note=payload["note"], created_by=user_id))
    await session.flush()
    return layout


async def planner_board(session: AsyncSession, *, property_id: uuid.UUID, date_from: date, date_to: date, building_id: uuid.UUID | None = None, floor_id: uuid.UUID | None = None) -> dict:
    await _ensure_property(session, property_id)
    # rooms
    stmt = (
        select(AccommodationUnit, AccommodationCategory)
        .join(AccommodationCategory, AccommodationCategory.id == AccommodationUnit.accommodation_category_id)
        .where(AccommodationUnit.property_id == property_id)
        .order_by(AccommodationUnit.code)
    )
    if building_id:
        stmt = stmt.where(AccommodationUnit.building_id == building_id)
    if floor_id:
        stmt = stmt.where(AccommodationUnit.floor_id == floor_id)
    rows = (await session.execute(stmt)).all()
    room_ids = [u.id for u, _ in rows]

    # housekeeping/maintenance signals (best-effort, latest relevant)
    hk_by_unit: dict[uuid.UUID, str] = {}
    maint_by_unit: dict[uuid.UUID, str] = {}
    if room_ids:
        # room status
        rs = (await session.execute(select(RoomStatus).where(RoomStatus.accommodation_unit_id.in_(room_ids)).order_by(RoomStatus.updated_at.desc()))).scalars().all()
        for r in rs:
            hk_by_unit.setdefault(r.accommodation_unit_id, r.housekeeping_status)
        # open maintenance
        mr = (await session.execute(select(MaintenanceRequest).where(MaintenanceRequest.accommodation_unit_id.in_(room_ids), MaintenanceRequest.status.in_(["open", "in_progress"])) )).scalars().all()
        for m in mr:
            maint_by_unit[m.accommodation_unit_id] = m.status

    # reservations overlapping [date_from, date_to)
    res_stmt = (
        select(Reservation, GuestProfile)
        .join(GuestProfile, GuestProfile.id == Reservation.guest_profile_id, isouter=True)
        .where(
            Reservation.property_id == property_id,
            Reservation.status_code.not_in(["cancelled", "no_show"]),
            Reservation.check_in_date < date_to,
            Reservation.check_out_date > date_from,
        )
        .order_by(Reservation.check_in_date)
    )
    if room_ids:
        # include unassigned reservations for property too? keep property-wide but mark unit null
        pass
    res_rows = (await session.execute(res_stmt)).all()

    def guest_name(g: GuestProfile | None) -> str | None:
        if not g:
            return None
        if g.guest_type == "company":
            return g.company_name or g.email or g.phone
        parts = [p for p in [g.first_name, g.last_name] if p]
        return " ".join(parts) or g.company_name or g.email or g.phone

    rooms_out = []
    for u, cat in rows:
        rooms_out.append({
            "id": u.id,
            "code": u.code,
            "name": u.name,
            "status": u.status,
            "property_id": u.property_id,
            "building_id": u.building_id,
            "floor_id": u.floor_id,
            "floor": u.floor,
            "category_id": cat.id,
            "category_name": cat.name,
            "category_type": cat.category_type,
            "capacity_adults": cat.capacity_adults,
            "capacity_children": cat.capacity_children,
            "housekeeping_status": hk_by_unit.get(u.id),
            "maintenance_status": maint_by_unit.get(u.id),
        })

    reservations_out = []
    for r, g in res_rows:
        reservations_out.append({
            "id": r.id,
            "code": r.code,
            "status_code": r.status_code,
            "guest_name": guest_name(g),
            "guest_profile_id": r.guest_profile_id,
            "accommodation_unit_id": r.accommodation_unit_id,
            "check_in_date": r.check_in_date,
            "check_out_date": r.check_out_date,
            "adults": r.adults,
            "children": r.children,
            "total_amount": float(r.total_amount or 0),
            "source": r.source,
            "version": r.version,
        })

    return {"date_from": date_from, "date_to": date_to, "rooms": rooms_out, "reservations": reservations_out}
