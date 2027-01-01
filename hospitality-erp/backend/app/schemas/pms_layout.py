import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import Field

from app.schemas.base import ApiModel


class BuildingCreate(ApiModel):
    property_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    kind: str = "building"
    description: str | None = None
    sort_order: int = 0


class BuildingUpdate(ApiModel):
    code: str | None = Field(default=None, min_length=1, max_length=40)
    name: str | None = Field(default=None, min_length=1, max_length=120)
    kind: str | None = None
    description: str | None = None
    sort_order: int | None = None
    status: str | None = None
    version: int | None = Field(default=None, ge=1)


class BuildingOut(ApiModel):
    id: uuid.UUID
    property_id: uuid.UUID
    code: str
    name: str
    kind: str
    description: str | None = None
    sort_order: int
    status: str
    version: int


class FloorCreate(ApiModel):
    property_id: uuid.UUID
    building_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    level: int = 0
    sort_order: int = 0


class FloorUpdate(ApiModel):
    code: str | None = Field(default=None, min_length=1, max_length=40)
    name: str | None = Field(default=None, min_length=1, max_length=120)
    level: int | None = None
    sort_order: int | None = None
    status: str | None = None
    version: int | None = Field(default=None, ge=1)


class FloorOut(ApiModel):
    id: uuid.UUID
    property_id: uuid.UUID
    building_id: uuid.UUID
    code: str
    name: str
    level: int
    sort_order: int
    status: str
    version: int


class FacilityCreate(ApiModel):
    property_id: uuid.UUID
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    kind: str = "facility"
    description: str | None = None


class FacilityUpdate(ApiModel):
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    code: str | None = Field(default=None, min_length=1, max_length=40)
    name: str | None = Field(default=None, min_length=1, max_length=120)
    kind: str | None = None
    description: str | None = None
    status: str | None = None
    version: int | None = Field(default=None, ge=1)


class FacilityOut(ApiModel):
    id: uuid.UUID
    property_id: uuid.UUID
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    code: str
    name: str
    kind: str
    status: str
    description: str | None = None
    version: int


class LayoutElementIn(ApiModel):
    id: uuid.UUID | None = None
    element_type: Literal["room", "facility", "shape", "label", "wall", "door", "window", "corridor"] = "shape"
    ref_type: Literal["room", "facility", "none"] = "none"
    ref_id: uuid.UUID | None = None
    label: str | None = None
    x: float = 0
    y: float = 0
    width: float = 120
    height: float = 80
    rotation: float = 0
    z_index: int = 0
    shape: str = "rect"
    style: dict[str, Any] | None = None
    points: dict[str, Any] | None = None
    locked: bool = False
    visible: bool = True


class LayoutElementOut(LayoutElementIn):
    id: uuid.UUID


class LayoutSave(ApiModel):
    property_id: uuid.UUID
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    scope_type: Literal["property", "building", "floor"] = "floor"
    name: str = Field(min_length=1, max_length=120)
    status: Literal["draft", "published"] = "draft"
    canvas_width: int = Field(default=1600, ge=200, le=10000)
    canvas_height: int = Field(default=900, ge=200, le=10000)
    grid_size: int = Field(default=10, ge=1, le=200)
    background: dict[str, Any] | None = None
    elements: list[LayoutElementIn] = Field(default_factory=list)
    note: str | None = None


class LayoutOut(ApiModel):
    id: uuid.UUID
    property_id: uuid.UUID
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    scope_type: str
    name: str
    status: str
    version_no: int
    canvas_width: int
    canvas_height: int
    grid_size: int
    background: dict[str, Any] | None = None
    published_at: datetime | None = None
    elements: list[LayoutElementOut] = Field(default_factory=list)


class LayoutVersionOut(ApiModel):
    id: uuid.UUID
    version_no: int
    status: str
    note: str | None = None
    created_at: datetime


class PlannerReservationOut(ApiModel):
    id: uuid.UUID
    code: str
    status_code: str
    guest_name: str | None = None
    guest_profile_id: uuid.UUID | None = None
    accommodation_unit_id: uuid.UUID | None = None
    check_in_date: date
    check_out_date: date
    adults: int = 1
    children: int = 0
    total_amount: float = 0
    source: str = "direct"
    version: int = 1


class PlannerRoomOut(ApiModel):
    id: uuid.UUID
    code: str
    name: str | None = None
    status: str
    property_id: uuid.UUID
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    floor: str | None = None
    category_id: uuid.UUID
    category_name: str | None = None
    category_type: str | None = None
    capacity_adults: int = 1
    capacity_children: int = 0
    housekeeping_status: str | None = None
    maintenance_status: str | None = None


class PlannerBoardOut(ApiModel):
    date_from: date
    date_to: date
    rooms: list[PlannerRoomOut]
    reservations: list[PlannerReservationOut]
