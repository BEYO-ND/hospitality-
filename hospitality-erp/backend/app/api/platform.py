"""Platform administration endpoints.

Guarded by an active platform_admin record, separate from tenant roles.
"""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.db import get_session_factory
from app.dependencies import get_bearer_claims
from app.schemas.platform import PlatformAdminCreate, PlatformAdminStatus, PlatformTenantCreate, PlatformTenantUpdate
from app.services import platform_admin as service

router = APIRouter(prefix="/api/v1/platform", tags=["platform-admin"])


async def require_platform_admin(
    claims: Annotated[dict | None, Depends(get_bearer_claims)],
) -> uuid.UUID:
    if claims is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required")
    user_id = uuid.UUID(claims["sub"])
    async with get_session_factory()() as session:
        if not await service.is_platform_admin(session, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Platform administrator required")
    return user_id


AdminId = Annotated[uuid.UUID, Depends(require_platform_admin)]


@router.get("/tenants")
async def list_tenants(admin_id: AdminId) -> list[dict]:
    async with get_session_factory()() as session:
        rows = await service.list_tenants(session)
    return [{"id": str(r.id), "code": r.code, "name": r.name, "status": r.status, "region_code": r.region_code} for r in rows]


@router.post("/tenants", status_code=status.HTTP_201_CREATED)
async def create_tenant(payload: PlatformTenantCreate, admin_id: AdminId) -> dict:
    async with get_session_factory()() as session:
        await session.execute(text("SELECT set_config('app.user_id', :uid, true)"), {"uid": str(admin_id)})
        try:
            row = await service.create_tenant(
                session, actor_id=admin_id, timezone_name=payload.timezone, **payload.model_dump(exclude={"timezone"})
            )
        except IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tenant code already exists")
        await session.commit()
    return {"id": str(row.id), "code": row.code, "status": row.status}


@router.patch("/tenants/{tenant_id}")
async def update_tenant(tenant_id: uuid.UUID, payload: PlatformTenantUpdate, admin_id: AdminId) -> dict:
    async with get_session_factory()() as session:
        await session.execute(text("SELECT set_config('app.user_id', :uid, true)"), {"uid": str(admin_id)})
        try:
            row = await service.update_tenant(
                session, tenant_id=tenant_id, actor_id=admin_id, **payload.model_dump(exclude_none=True)
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
        except service.PlatformAdminError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        await session.commit()
    return {"id": str(row.id), "name": row.name, "status": row.status}


@router.get("/admins")
async def list_admins(admin_id: AdminId) -> list[dict]:
    async with get_session_factory()() as session:
        rows = await service.list_admins(session)
    return [{"id": str(r.id), "user_id": str(r.user_id), "status": r.status} for r in rows]


@router.post("/admins", status_code=status.HTTP_201_CREATED)
async def create_admin(payload: PlatformAdminCreate, admin_id: AdminId) -> dict:
    async with get_session_factory()() as session:
        await session.execute(text("SELECT set_config('app.user_id', :uid, true)"), {"uid": str(admin_id)})
        try:
            row = await service.create_admin(session, user_id=payload.user_id, created_by=admin_id)
        except IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a platform admin")
        await session.commit()
    return {"id": str(row.id), "user_id": str(row.user_id), "status": row.status}


@router.patch("/admins/{user_id}")
async def set_admin_status(user_id: uuid.UUID, payload: PlatformAdminStatus, admin_id: AdminId) -> dict:
    async with get_session_factory()() as session:
        await session.execute(text("SELECT set_config('app.user_id', :uid, true)"), {"uid": str(admin_id)})
        try:
            row = await service.set_admin_status(session, user_id=user_id, status_value=payload.status, actor_id=admin_id)
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform admin not found")
        except service.PlatformAdminError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        await session.commit()
    return {"user_id": str(row.user_id), "status": row.status}
