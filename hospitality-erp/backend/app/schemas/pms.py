"""PMS reservation schemas."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class ReservationCreate(ApiModel):
    property_id: uuid.UUID
    guest_profile_id: uuid.UUID
    accommodation_category_id: uuid.UUID
    accommodation_unit_id: uuid.UUID | None = None
    rate_plan_version_id: uuid.UUID | None = None
    status_code: str = "tentative"
    check_in_date: date
    check_out_date: date
    adults: int = Field(default=1, ge=1)
    children: int = Field(default=0, ge=0)
    source: str = "direct"
    base_amount: Decimal = Field(default=Decimal("0"), ge=0)
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0)
    code: str | None = None
    tentative_expires_at: datetime | None = None


class ReservationOut(ApiModel):
    id: uuid.UUID
    code: str
    status_code: str
    property_id: uuid.UUID | None = None
    property_code: str | None = None
    property_name: str | None = None
    guest_profile_id: uuid.UUID | None = None
    guest_name: str | None = None
    guest_email: str | None = None
    guest_phone: str | None = None
    check_in_date: date
    check_out_date: date
    accommodation_unit_id: uuid.UUID | None
    total_amount: Decimal
    version: int
    adults: int = 1
    children: int = 0
    source: str = "direct"


class ReservationAction(ApiModel):
    reason: str | None = None


class ReservationUpdate(ApiModel):
    check_in_date: date | None = None
    check_out_date: date | None = None
    accommodation_unit_id: uuid.UUID | None = None
    adults: int | None = Field(default=None, ge=1)
    children: int | None = Field(default=None, ge=0)
    # Optimistic lock: omit to keep last-write-wins behavior.
    version: int | None = Field(default=None, ge=1)


class RatePlanCreate(ApiModel):
    property_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None


class RatePlanVersionCreate(ApiModel):
    effective_from: date
    effective_to: date | None = None
    status: str = "draft"
    cancellation_policy: dict | None = None


class RateCreate(ApiModel):
    accommodation_category_id: uuid.UUID
    amount: Decimal = Field(ge=0)
    min_stay_nights: int = Field(default=1, ge=1)
    max_stay_nights: int | None = Field(default=None, ge=1)
    season_id: uuid.UUID | None = None
    status: str = "active"


class AvailabilityBlockCreate(ApiModel):
    property_id: uuid.UUID
    accommodation_unit_id: uuid.UUID
    start_date: date
    end_date: date
    reason: str = "maintenance"
    notes: str | None = None


class AccommodationCategoryCreate(ApiModel):
    property_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    category_type: str = "room"
    capacity_adults: int = Field(default=1, ge=1)
    capacity_children: int = Field(default=0, ge=0)


class AccommodationUnitCreate(ApiModel):
    property_id: uuid.UUID
    accommodation_category_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str | None = None
    floor: str | None = None
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    area_sqm: Decimal | None = Field(default=None, ge=0)


class AccommodationUnitUpdate(ApiModel):
    code: str | None = Field(default=None, min_length=1, max_length=40)
    name: str | None = None
    status: str | None = None
    floor: str | None = None
    building_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    accommodation_category_id: uuid.UUID | None = None
