"""Audit log read endpoint."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.services.audit import list_audit

router = APIRouter(prefix="/api/v1", tags=["audit"])


@router.get("/audit-log")
async def read_audit_log(
    principal: Annotated[TenantPrincipal, Depends(require_permission("audit.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    rows = await list_audit(session, limit=limit)
    return [
        {
            "id": str(row.id),
            "action_code": row.action_code,
            "resource_type": row.resource_type,
            "resource_id": str(row.resource_id) if row.resource_id else None,
            "actor_id": str(row.actor_id) if row.actor_id else None,
            "performed_at": row.performed_at.isoformat(),
            "result": row.result,
            "details": row.details,
        }
        for row in rows
    ]
