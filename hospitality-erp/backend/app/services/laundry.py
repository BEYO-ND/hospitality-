"""Laundry job services (DB-10, R-21/R-22)."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.laundry import Job, JobEvent, JobLine, LinenBatch, LinenConditionLog, LinenException
from app.services.outbox import emit_event


class LaundryError(Exception):
    """Base class for laundry failures."""


async def create_job(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    service_mode: str,
    job_type: str,
    created_by: uuid.UUID,
    provider_id: uuid.UUID | None = None,
    job_number: str | None = None,
) -> Job:
    if service_mode == "outsourced":
        if provider_id is None:
            raise LaundryError("Outsourced job requires a provider")
        provider_status = (
            await session.execute(text("SELECT status FROM laundry.provider WHERE id = :id"), {"id": provider_id})
        ).scalar_one_or_none()
        if provider_status != "active":
            raise LaundryError("Provider is not active")
    elif service_mode == "internal":
        if provider_id is not None:
            raise LaundryError("Internal job cannot have a provider")
    else:
        raise LaundryError("service_mode must be internal or outsourced")
    job = Job(
        tenant_id=tenant_id,
        property_id=property_id,
        provider_id=provider_id,
        job_number=job_number or f"LJ-{uuid.uuid4().hex[:8].upper()}",
        service_mode=service_mode,
        job_type=job_type,
        status="draft",
        created_by=created_by,
    )
    session.add(job)
    await session.flush()
    return job


async def add_job_line(
    session: AsyncSession,
    *,
    job: Job,
    linen_type_id: uuid.UUID,
    condition_code: str,
    quantity: Decimal,
    linen_batch_id: uuid.UUID | None = None,
    unit_cost: Decimal = Decimal("0"),
) -> JobLine:
    if job.status != "draft":
        raise LaundryError("Lines can only be added to a draft job")
    if quantity <= 0:
        raise LaundryError("Quantity must be positive")
    line = JobLine(
        tenant_id=job.tenant_id,
        property_id=job.property_id,
        job_id=job.id,
        linen_type_id=linen_type_id,
        linen_batch_id=linen_batch_id,
        condition_code=condition_code,
        quantity=quantity,
        unit_cost=unit_cost,
        total_cost=(quantity * unit_cost).quantize(Decimal("0.0001")),
    )
    session.add(line)
    await session.flush()
    return line


async def _event(
    session: AsyncSession, job: Job, event_type: str, recorded_by: uuid.UUID, details: dict | None = None
) -> None:
    session.add(
        JobEvent(
            tenant_id=job.tenant_id,
            property_id=job.property_id,
            job_id=job.id,
            event_type=event_type,
            details=details,
            recorded_by=recorded_by,
            occurred_at=datetime.now(timezone.utc),
        )
    )


async def dispatch_job(session: AsyncSession, *, job_id: uuid.UUID, changed_by: uuid.UUID) -> Job:
    job = await session.get(Job, job_id)
    if job is None:
        raise LookupError("Job not found")
    if job.status not in ("draft", "collected"):
        raise LaundryError("Job cannot be dispatched in its current status")
    job.status = "dispatched"
    job.dispatch_at = datetime.now(timezone.utc)
    await _event(session, job, "dispatched", changed_by)
    await session.flush()
    return job


async def receive_job(session: AsyncSession, *, job_id: uuid.UUID, changed_by: uuid.UUID) -> Job:
    job = await session.get(Job, job_id)
    if job is None:
        raise LookupError("Job not found")
    if job.status != "dispatched":
        raise LaundryError("Only a dispatched job can be received")
    job.status = "received"
    job.received_at = datetime.now(timezone.utc)
    await _event(session, job, "received", changed_by)
    await session.flush()
    return job


async def complete_job(session: AsyncSession, *, job_id: uuid.UUID, changed_by: uuid.UUID) -> Job:
    job = await session.get(Job, job_id)
    if job is None:
        raise LookupError("Job not found")
    if job.status != "received":
        raise LaundryError("Only a received job can be completed")
    total = (
        await session.execute(select(func.coalesce(func.sum(JobLine.total_cost), 0)).where(JobLine.job_id == job.id))
    ).scalar_one()
    job.total_cost = Decimal(total).quantize(Decimal("0.0001"))
    job.status = "completed"
    job.completed_at = datetime.now(timezone.utc)
    await _event(session, job, "completed", changed_by, {"total_cost": str(job.total_cost)})
    await session.flush()
    await emit_event(
        session,
        tenant_id=job.tenant_id,
        event_type="laundry.job.completed",
        aggregate_type="laundry_job",
        aggregate_id=job.id,
        property_id=job.property_id,
        payload={"job_id": str(job.id), "total_cost": str(job.total_cost)},
    )
    return job


async def change_linen_condition(
    session: AsyncSession,
    *,
    linen_batch_id: uuid.UUID,
    to_code: str,
    changed_by: uuid.UUID,
    quantity: Decimal,
    job_line_id: uuid.UUID | None = None,
    reason: str | None = None,
) -> LinenConditionLog:
    """Append a condition log and update the batch, validating the R-21 transition."""
    batch = await session.get(LinenBatch, linen_batch_id)
    if batch is None:
        raise LookupError("Linen batch not found")
    if quantity <= 0:
        raise LaundryError("Quantity must be positive")
    from_code = batch.condition_code
    if from_code == to_code:
        raise LaundryError("Batch is already in that condition")
    allowed = (
        await session.execute(
            text(
                "SELECT is_allowed FROM laundry.linen_condition_transition WHERE from_code = :f AND to_code = :t"
            ),
            {"f": from_code, "t": to_code},
        )
    ).scalar_one_or_none()
    if not allowed:
        raise LaundryError(f"{from_code} -> {to_code} is not an allowed condition transition")

    now = datetime.now(timezone.utc)
    log = LinenConditionLog(
        tenant_id=batch.tenant_id,
        property_id=batch.property_id,
        linen_batch_id=batch.id,
        job_line_id=job_line_id,
        from_code=from_code,
        to_code=to_code,
        quantity=quantity,
        reason=reason,
        changed_by=changed_by,
        changed_at=now,
    )
    session.add(log)
    batch.condition_code = to_code
    await session.flush()

    if to_code in ("damaged", "missing", "discarded"):
        session.add(
            LinenException(
                tenant_id=batch.tenant_id,
                property_id=batch.property_id,
                linen_batch_id=batch.id,
                job_line_id=job_line_id,
                exception_type=to_code,
                quantity=quantity,
                occurred_at=now,
                created_by=changed_by,
            )
        )
    await session.flush()
    return log
