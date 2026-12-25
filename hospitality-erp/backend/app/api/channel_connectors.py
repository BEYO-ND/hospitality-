"""Admin endpoints for channel mappings (provider-agnostic foundation)."""
from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.schemas.base import ApiModel
from app.services import channel_connectors as service

router = APIRouter(prefix="/api/v1", tags=["channel-connectors"])


class ChannelMappingCreate(ApiModel):
    property_id: uuid.UUID
    provider: str = Field(min_length=1, max_length=60)
    local_entity_type: str = Field(min_length=1, max_length=60)
    local_entity_id: uuid.UUID
    external_entity_type: str = Field(min_length=1, max_length=60)
    external_entity_id: str = Field(min_length=1, max_length=160)
    external_entity_name: str | None = None
    direction: str = "both"
    connection_id: uuid.UUID | None = None
    metadata: dict[str, Any] = {}


@router.get("/channel-mappings")
async def list_channel_mappings(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.channel_mapping.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID | None = None,
    provider: str | None = None,
) -> list[dict]:
    rows = await service.list_channel_mappings(session, property_id=property_id, provider=provider)
    return [
        {
            "id": str(r.id),
            "property_id": str(r.property_id),
            "connection_id": str(r.connection_id) if r.connection_id else None,
            "provider": r.provider,
            "direction": r.direction,
            "local_entity_type": r.local_entity_type,
            "local_entity_id": str(r.local_entity_id),
            "external_entity_type": r.external_entity_type,
            "external_entity_id": r.external_entity_id,
            "external_entity_name": r.external_entity_name,
            "is_active": r.is_active,
            "metadata": r.metadata_,
        }
        for r in rows
    ]


@router.post("/channel-mappings", status_code=status.HTTP_201_CREATED)
async def create_channel_mapping(
    payload: ChannelMappingCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.channel_mapping.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await service.upsert_channel_mapping(
        session,
        tenant_id=principal.tenant_id,
        property_id=payload.property_id,
        provider=payload.provider.strip().lower(),
        local_entity_type=payload.local_entity_type,
        local_entity_id=payload.local_entity_id,
        external_entity_type=payload.external_entity_type,
        external_entity_id=payload.external_entity_id,
        external_entity_name=payload.external_entity_name,
        direction=payload.direction,
        connection_id=payload.connection_id,
        metadata=payload.metadata,
        created_by=principal.user_id,
    )
    return {"id": str(row.id), "provider": row.provider, "external_entity_id": row.external_entity_id}


@router.get("/channel-sync-jobs")
async def list_channel_sync_jobs(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    provider: str | None = None,
    status_filter: str | None = None,
) -> list[dict]:
    rows = await service.list_channel_sync_jobs(session, provider=provider, status=status_filter)
    return [
        {
            "id": str(r.id),
            "provider": r.provider,
            "direction": r.direction,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "status": r.status,
            "attempts": r.attempts,
            "last_error": r.last_error,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/channel-inbox-events")
async def list_channel_inbox_events(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    provider: str | None = None,
    status_filter: str | None = None,
) -> list[dict]:
    rows = await service.list_channel_inbox_events(session, provider=provider, status=status_filter)
    return [
        {
            "id": str(r.id),
            "provider": r.provider,
            "event_type": r.event_type,
            "external_event_id": r.external_event_id,
            "status": r.status,
            "signature_valid": r.signature_valid,
            "error_message": r.error_message,
            "received_at": r.received_at.isoformat(),
            "processed_at": r.processed_at.isoformat() if r.processed_at else None,
        }
        for r in rows
    ]



@router.post("/channel-sync-jobs/process")
async def process_channel_sync_jobs(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.outbox.retry"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    limit: int = 50,
) -> dict:
    return await service.process_pending_channel_sync_jobs(session, limit=limit)


class ChannelInboxCreate(ApiModel):
    provider: str = Field(min_length=1, max_length=60)
    event_type: str = Field(min_length=1, max_length=120)
    external_event_id: str | None = None
    connection_id: uuid.UUID | None = None
    signature_valid: bool | None = None
    payload: dict[str, Any] = {}


@router.post("/channel-inbox-events", status_code=status.HTTP_201_CREATED)
async def create_channel_inbox_event(
    payload: ChannelInboxCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.connection.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await service.record_channel_inbox_event(
        session,
        tenant_id=principal.tenant_id,
        provider=payload.provider.strip().lower(),
        event_type=payload.event_type,
        payload=payload.payload,
        connection_id=payload.connection_id,
        external_event_id=payload.external_event_id,
        signature_valid=payload.signature_valid,
    )
    return {"id": str(row.id), "status": row.status, "payload_hash": row.payload_hash}
