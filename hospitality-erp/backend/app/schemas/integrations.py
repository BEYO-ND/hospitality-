"""Integration administration schemas."""
import uuid

from pydantic import BaseModel, Field


class NotificationTemplateCreate(BaseModel):
    code: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=160)
    channel: str = "email"
    subject_template: str
    body_template: str


class WebhookEndpointCreate(BaseModel):
    integration_connection_id: uuid.UUID
    endpoint_url: str = Field(min_length=1, max_length=500)
    secret_ref: str = Field(min_length=1, max_length=255)
    is_active: bool = True


class NotificationCreate(BaseModel):
    template_id: uuid.UUID
    recipient_code: str = Field(min_length=1, max_length=160)
    payload: dict = {}
    event_id: uuid.UUID | None = None


class IntegrationConnectionCreate(BaseModel):
    provider: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=160)
    config: dict = {}
