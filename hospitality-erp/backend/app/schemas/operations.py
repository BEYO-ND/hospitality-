"""Housekeeping and room-status schemas."""
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class TaskCreate(ApiModel):
    property_id: uuid.UUID
    accommodation_unit_id: uuid.UUID
    task_type_id: uuid.UUID
    priority: str = "normal"
    due_at: datetime | None = None
    assigned_to_employee_id: uuid.UUID | None = None


class TaskAssign(ApiModel):
    employee_id: uuid.UUID


class TaskComplete(ApiModel):
    inspection_required: bool = False


class InspectionItem(ApiModel):
    item_name: str
    result: str
    notes: str | None = None


class InspectionCreate(ApiModel):
    task_id: uuid.UUID
    inspector_employee_id: uuid.UUID | None = None
    result: str
    items: list[InspectionItem] = Field(min_length=1)


class MaintenanceRequestCreate(ApiModel):
    property_id: uuid.UUID
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    asset_id: uuid.UUID | None = None
    accommodation_unit_id: uuid.UUID | None = None
    priority: str = "normal"


class WorkOrderCreate(ApiModel):
    property_id: uuid.UUID
    work_order_type: str = "corrective"
    maintenance_request_id: uuid.UUID | None = None
    asset_id: uuid.UUID | None = None
    accommodation_unit_id: uuid.UUID | None = None
    priority: str = "normal"


class WorkOrderLineCreate(ApiModel):
    description: str = Field(min_length=1, max_length=255)
    labor_hours: Decimal | None = Field(default=None, ge=0)
    labor_rate: Decimal | None = Field(default=None, ge=0)
    part_item_id: uuid.UUID | None = None
    quantity: Decimal | None = Field(default=None, ge=0)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    stock_movement_id: uuid.UUID | None = None
