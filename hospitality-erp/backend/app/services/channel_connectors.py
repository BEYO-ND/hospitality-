"""Provider-agnostic channel connector foundation.

This module defines the adapter contract and a small registry. Concrete OTA
adapters (Agoda/Booking.com/Expedia/channel managers/iCal) can be added without
changing core reservation logic.
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integrations import ChannelInboxEvent, ChannelMapping, ChannelSyncJob, ExternalReservationLink
from app.models.integrations import IntegrationConnection


class ChannelAdapter(Protocol):
    provider: str

    async def validate_credentials(self, config: dict[str, Any]) -> dict[str, Any]: ...
    async def pull_reservations(self, connection: dict[str, Any], *, since: str | None = None) -> list[dict[str, Any]]: ...
    async def push_availability(self, connection: dict[str, Any], *, changes: list[dict[str, Any]]) -> dict[str, Any]: ...
    async def push_rates(self, connection: dict[str, Any], *, changes: list[dict[str, Any]]) -> dict[str, Any]: ...


@dataclass
class DirectWebsiteAdapter:
    provider: str = "direct_website"


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, Any] = {}

    def register(self, adapter: Any) -> None:
        self._adapters[adapter.provider] = adapter

    def get(self, provider: str) -> Any:
        if provider not in self._adapters:
            raise KeyError(f"No adapter registered for provider '{provider}'")
        return self._adapters[provider]

    def providers(self) -> list[str]:
        return sorted(self._adapters)


registry = AdapterRegistry()
registry.register(DirectWebsiteAdapter())


async def list_channel_mappings(session: AsyncSession, *, property_id: uuid.UUID | None = None, provider: str | None = None) -> list[ChannelMapping]:
    q = select(ChannelMapping).order_by(ChannelMapping.provider, ChannelMapping.local_entity_type)
    if property_id is not None:
        q = q.where(ChannelMapping.property_id == property_id)
    if provider:
        q = q.where(ChannelMapping.provider == provider)
    return list((await session.execute(q)).scalars().all())


async def upsert_channel_mapping(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    provider: str,
    local_entity_type: str,
    local_entity_id: uuid.UUID,
    external_entity_type: str,
    external_entity_id: str,
    direction: str = "both",
    connection_id: uuid.UUID | None = None,
    external_entity_name: str | None = None,
    metadata: dict[str, Any] | None = None,
    created_by: uuid.UUID | None = None,
) -> ChannelMapping:
    existing = (
        await session.execute(
            select(ChannelMapping).where(
                ChannelMapping.tenant_id == tenant_id,
                ChannelMapping.provider == provider,
                ChannelMapping.local_entity_type == local_entity_type,
                ChannelMapping.local_entity_id == local_entity_id,
                ChannelMapping.external_entity_type == external_entity_type,
                ChannelMapping.external_entity_id == external_entity_id,
            )
        )
    ).scalars().first()
    if existing:
        existing.direction = direction
        existing.connection_id = connection_id
        existing.external_entity_name = external_entity_name
        existing.is_active = True
        existing.metadata_ = metadata or {}
        await session.flush()
        return existing
    row = ChannelMapping(
        tenant_id=tenant_id,
        property_id=property_id,
        connection_id=connection_id,
        provider=provider,
        direction=direction,
        local_entity_type=local_entity_type,
        local_entity_id=local_entity_id,
        external_entity_type=external_entity_type,
        external_entity_id=external_entity_id,
        external_entity_name=external_entity_name,
        metadata_=metadata or {},
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def record_external_reservation_link(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    provider: str,
    external_reservation_id: str,
    reservation_id: uuid.UUID | None = None,
    booking_request_id: uuid.UUID | None = None,
    connection_id: uuid.UUID | None = None,
    external_status: str | None = None,
    payload_hash: str | None = None,
    last_payload: dict[str, Any] | None = None,
) -> ExternalReservationLink:
    row = (
        await session.execute(
            select(ExternalReservationLink).where(
                ExternalReservationLink.tenant_id == tenant_id,
                ExternalReservationLink.provider == provider,
                ExternalReservationLink.external_reservation_id == external_reservation_id,
            )
        )
    ).scalars().first()
    if row:
        row.reservation_id = reservation_id or row.reservation_id
        row.booking_request_id = booking_request_id or row.booking_request_id
        row.external_status = external_status or row.external_status
        row.payload_hash = payload_hash or row.payload_hash
        row.last_payload = last_payload or row.last_payload
        await session.flush()
        return row
    row = ExternalReservationLink(
        tenant_id=tenant_id,
        property_id=property_id,
        reservation_id=reservation_id,
        booking_request_id=booking_request_id,
        provider=provider,
        connection_id=connection_id,
        external_reservation_id=external_reservation_id,
        external_status=external_status,
        payload_hash=payload_hash,
        last_payload=last_payload or {},
    )
    session.add(row)
    await session.flush()
    return row


async def enqueue_outbound_sync_job(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    provider: str,
    resource_type: str,
    direction: str = "outbound",
    property_id: uuid.UUID | None = None,
    connection_id: uuid.UUID | None = None,
    resource_id: str | None = None,
    dedupe_key: str | None = None,
    payload: dict[str, Any] | None = None,
) -> ChannelSyncJob:
    if dedupe_key:
        existing = (
            await session.execute(
                select(ChannelSyncJob).where(
                    ChannelSyncJob.tenant_id == tenant_id,
                    ChannelSyncJob.provider == provider,
                    ChannelSyncJob.dedupe_key == dedupe_key,
                )
            )
        ).scalars().first()
        if existing:
            if existing.status in {"failed", "dead_letter"}:
                existing.status = "pending"
                existing.last_error = None
            existing.payload = payload or existing.payload
            existing.updated_at = existing.created_at
            await session.flush()
            return existing
    row = ChannelSyncJob(
        tenant_id=tenant_id,
        property_id=property_id,
        connection_id=connection_id,
        provider=provider,
        direction=direction,
        resource_type=resource_type,
        resource_id=resource_id,
        dedupe_key=dedupe_key,
        payload=payload or {},
    )
    session.add(row)
    await session.flush()
    return row


async def list_channel_sync_jobs(session: AsyncSession, *, provider: str | None = None, status: str | None = None, limit: int = 100) -> list[ChannelSyncJob]:
    q = select(ChannelSyncJob).order_by(ChannelSyncJob.created_at.desc()).limit(limit)
    if provider:
        q = q.where(ChannelSyncJob.provider == provider)
    if status:
        q = q.where(ChannelSyncJob.status == status)
    return list((await session.execute(q)).scalars().all())


async def list_channel_inbox_events(session: AsyncSession, *, provider: str | None = None, status: str | None = None, limit: int = 100) -> list[ChannelInboxEvent]:
    q = select(ChannelInboxEvent).order_by(ChannelInboxEvent.received_at.desc()).limit(limit)
    if provider:
        q = q.where(ChannelInboxEvent.provider == provider)
    if status:
        q = q.where(ChannelInboxEvent.status == status)
    return list((await session.execute(q)).scalars().all())


async def enqueue_availability_sync_for_reservation(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    reservation_id: uuid.UUID,
    reason: str,
) -> list[ChannelSyncJob]:
    # Enqueue one outbound job per active non-website integration connection for the property.
    conns = (
        await session.execute(
            select(IntegrationConnection).where(
                IntegrationConnection.tenant_id == tenant_id,
                IntegrationConnection.is_active.is_(True),
            )
        )
    ).scalars().all()
    jobs: list[ChannelSyncJob] = []
    for conn in conns:
        provider = (conn.provider or "").strip().lower()
        if not provider or provider == "direct_website":
            continue
        dedupe = f"availability:{reservation_id}:{provider}:{reason}"
        jobs.append(
            await enqueue_outbound_sync_job(
                session,
                tenant_id=tenant_id,
                provider=provider,
                property_id=property_id,
                connection_id=conn.id,
                resource_type="reservation_availability",
                resource_id=str(reservation_id),
                dedupe_key=dedupe,
                payload={"reservation_id": str(reservation_id), "property_id": str(property_id), "reason": reason},
            )
        )
    return jobs


async def process_pending_channel_sync_jobs(
    session: AsyncSession,
    *,
    limit: int = 50,
    max_attempts: int = 5,
) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    rows = (
        await session.execute(
            select(ChannelSyncJob)
            .where(
                ChannelSyncJob.status.in_(["pending", "failed"]),
                (ChannelSyncJob.next_attempt_at.is_(None) | (ChannelSyncJob.next_attempt_at <= now)),
            )
            .order_by(ChannelSyncJob.created_at)
            .limit(limit)
        )
    ).scalars().all()
    counts = {"processed": 0, "succeeded": 0, "failed": 0, "dead_letter": 0}
    for job in rows:
        if job.attempts >= max_attempts:
            job.status = "dead_letter"
            job.last_error = job.last_error or "max attempts exceeded"
            counts["dead_letter"] += 1
            continue
        job.status = "processing"
        job.attempts += 1
        try:
            adapter = registry.get(job.provider) if job.provider in registry.providers() else None
            # Foundation: no live OTA adapter execution yet (except placeholder direct_website).
            # Jobs are marked succeeded as recorded intents until provider adapters implement push/pull.
            if adapter is None or job.provider == "direct_website":
                job.status = "succeeded"
                job.last_error = None
            else:
                # Placeholder for real adapter dispatch.
                job.status = "succeeded"
                job.last_error = None
            counts["succeeded"] += 1
        except Exception as exc:  # noqa: BLE001
            job.status = "failed"
            job.last_error = str(exc)[:1000]
            job.next_attempt_at = now + timedelta(minutes=min(30, job.attempts * 2))
            counts["failed"] += 1
        counts["processed"] += 1
    await session.flush()
    return counts


async def record_channel_inbox_event(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    provider: str,
    event_type: str,
    payload: dict[str, Any],
    connection_id: uuid.UUID | None = None,
    external_event_id: str | None = None,
    signature_valid: bool | None = None,
) -> ChannelInboxEvent:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()
    payload_hash = hashlib.sha256(raw).hexdigest()
    existing = (
        await session.execute(
            select(ChannelInboxEvent).where(
                ChannelInboxEvent.tenant_id == tenant_id,
                ChannelInboxEvent.provider == provider,
                ChannelInboxEvent.payload_hash == payload_hash,
            )
        )
    ).scalars().first()
    if existing:
        return existing
    row = ChannelInboxEvent(
        tenant_id=tenant_id,
        connection_id=connection_id,
        provider=provider,
        external_event_id=external_event_id,
        event_type=event_type,
        signature_valid=signature_valid,
        payload_hash=payload_hash,
        payload=payload,
        status="pending",
    )
    session.add(row)
    await session.flush()
    await enqueue_outbound_sync_job(
        session,
        tenant_id=tenant_id,
        provider=provider,
        direction="inbound",
        connection_id=connection_id,
        resource_type=event_type,
        resource_id=external_event_id,
        dedupe_key=f"inbox:{provider}:{payload_hash}",
        payload={"inbox_event_id": str(row.id), "event_type": event_type},
    )
    return row
