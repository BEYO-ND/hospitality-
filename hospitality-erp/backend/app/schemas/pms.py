"""PMS reservation schemas."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ReservationCreate(BaseModel):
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


class ReservationOut(BaseModel):
    id: uuid.UUID
    code: str
    status_code: str
    check_in_date: date
    check_out_date: date
    accommodation_unit_id: uuid.UUID | None
    total_amount: Decimal


class ReservationAction(BaseModel):
    reason: str | None = None


class ReservationUpdate(BaseModel):
    check_in_date: date | None = None
    check_out_date: date | None = None
    accommodation_unit_id: uuid.UUID | None = None
    adults: int | None = Field(default=None, ge=1)
    children: int | None = Field(default=None, ge=0)


class RatePlanCreate(BaseModel):
    property_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None


class RatePlanVersionCreate(BaseModel):
    effective_from: date
    effective_to: date | None = None
    status: str = "draft"
    cancellation_policy: dict | None = None


class RateCreate(BaseModel):
    accommodation_category_id: uuid.UUID
    amount: Decimal = Field(ge=0)
    min_stay_nights: int = Field(default=1, ge=1)
    max_stay_nights: int | None = Field(default=None, ge=1)
    season_id: uuid.UUID | None = None
    status: str = "active"


class AvailabilityBlockCreate(BaseModel):
    property_id: uuid.UUID
    accommodation_unit_id: uuid.UUID
    start_date: date
    end_date: date
    reason: str = "maintenance"
    notes: str | None = None


class AccommodationCategoryCreate(BaseModel):
    property_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    category_type: str = "room"
    capacity_adults: int = Field(default=1, ge=1)
    capacity_children: int = Field(default=0, ge=0)


class AccommodationUnitCreate(BaseModel):
    property_id: uuid.UUID
    accommodation_category_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str | None = None
    floor: str | None = None
    area_sqm: Decimal | None = Field(default=None, ge=0)
