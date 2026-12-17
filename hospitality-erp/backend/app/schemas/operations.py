"""Housekeeping and room-status schemas."""
import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    property_id: uuid.UUID
    accommodation_unit_id: uuid.UUID
    task_type_id: uuid.UUID
    priority: str = "normal"
    due_at: datetime | None = None
    assigned_to_employee_id: uuid.UUID | None = None


class TaskAssign(BaseModel):
    employee_id: uuid.UUID


class TaskComplete(BaseModel):
    inspection_required: bool = False


class InspectionItem(BaseModel):
    item_name: str
    result: str
    notes: str | None = None


class InspectionCreate(BaseModel):
    task_id: uuid.UUID
    inspector_employee_id: uuid.UUID | None = None
    result: str
    items: list[InspectionItem] = Field(min_length=1)
