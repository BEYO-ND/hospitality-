"""Organization and property API schemas."""
import uuid
from datetime import date

from pydantic import Field

from app.schemas.base import ApiModel


class OrganizationCreate(ApiModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    organization_type: str
    parent_organization_id: uuid.UUID | None = None


class LegalEntityCreate(ApiModel):
    organization_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    legal_name: str = Field(min_length=1, max_length=200)
    registration_number: str | None = None
    tax_id: str | None = None
    address: dict | None = None


class PropertyCreate(ApiModel):
    organization_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    property_type: str
    timezone: str = "UTC"
    address: dict | None = None


class DepartmentCreate(ApiModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    department_type: str
    parent_department_id: uuid.UUID | None = None


class PropertyFinanceSetup(ApiModel):
    property_id: uuid.UUID
    legal_entity_id: uuid.UUID
    effective_from: date
    accounting_book_code: str = Field(min_length=1, max_length=40)
    accounting_book_name: str = Field(min_length=1, max_length=160)


class PropertyLegalEntityCreate(ApiModel):
    legal_entity_id: uuid.UUID
    relationship_type: str
    is_primary: bool = False
    effective_from: date
    effective_to: date | None = None
