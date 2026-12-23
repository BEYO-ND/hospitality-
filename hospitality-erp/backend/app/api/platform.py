"""Platform administration endpoints.

Guarded by an active platform_admin record, separate from tenant roles.
"""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.concurrency import ensure_version
from app.db import get_session_factory
from app.dependencies import get_bearer_claims
from app.models.identity import User
from app.models.platform import Module, Plan, PlanModule, PlatformAdmin
from app.models.tenancy import Tenant
from app.schemas.platform import (
    PlanModuleLink,
    PlatformAdminCreate,
    PlatformAdminStatus,
    PlatformModuleCreate,
    PlatformPlanCreate,
    PlatformTenantAdminCreate,
    PlatformTenantCreate,
    PlatformTenantUpdate,
)
from app.services import platform_admin as service
from app.services.access_admin import ensure_tenant_admin
from app.services.auth import revoke_all_for_tenant, revoke_all_sessions_for_user
from app.tenant_context import tenant_session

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


@router.get("/me")
async def platform_admin_me(admin_id: AdminId) -> dict:
    """Lets the shell gate platform administration without exposing tenant data."""
    return {"is_platform_admin": True}


@router.get("/stats")
async def platform_stats(admin_id: AdminId) -> dict:
    """Platform-wide counts from the global tables (no tenant scan needed)."""
    async with get_session_factory()() as session:
        total_users = (await session.execute(select(func.count()).select_from(User))).scalar_one()
        active_users = (
            await session.execute(select(func.count()).select_from(User).where(User.status == "active"))
        ).scalar_one()
        active_admins = (
            await session.execute(
                select(func.count()).select_from(PlatformAdmin).where(PlatformAdmin.status == "active")
            )
        ).scalar_one()
        tenants = dict(
            (await session.execute(select(Tenant.status, func.count()).group_by(Tenant.status))).all()
        )
    return {
        "users": {"total": total_users, "active": active_users},
        "platform_admins": {"active": active_admins},
        "tenants": tenants,
    }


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
        tenant = await session.get(Tenant, tenant_id)
        if tenant is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
        ensure_version(tenant, payload.version)
        try:
            row = await service.update_tenant(
                session,
                tenant_id=tenant_id,
                actor_id=admin_id,
                **payload.model_dump(exclude_none=True, exclude={"version"}),
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
        except service.PlatformAdminError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        await session.commit()
    if row.status in ("suspended", "cancelled"):
        # A disabled tenant must not keep live sessions.
        async with tenant_session(row.id) as tenant_db:
            await revoke_all_for_tenant(tenant_db, row.id)
    return {"id": str(row.id), "name": row.name, "status": row.status, "version": row.version}


@router.post("/tenants/{tenant_id}/admins", status_code=status.HTTP_201_CREATED)
async def create_tenant_admin(
    tenant_id: uuid.UUID,
    payload: PlatformTenantAdminCreate,
    admin_id: AdminId,
) -> dict:
    """Create (or reuse) a user and make them an administrator of one tenant."""
    async with get_session_factory()() as session:
        tenant = await session.get(Tenant, tenant_id)
        if tenant is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")
    async with tenant_session(tenant_id) as session:
        try:
            return await ensure_tenant_admin(
                session,
                tenant_id=tenant_id,
                email=payload.email,
                password=payload.password,
                display_name=payload.display_name,
                role_ids=payload.role_ids,
                actor_id=admin_id,
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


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
        current = (
            await session.execute(select(PlatformAdmin).where(PlatformAdmin.user_id == user_id))
        ).scalars().first()
        if current is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform admin not found")
        ensure_version(current, payload.version)
        try:
            row = await service.set_admin_status(session, user_id=user_id, status_value=payload.status, actor_id=admin_id)
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform admin not found")
        except service.PlatformAdminError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        await session.commit()
    if payload.status == "suspended":
        # Suspension takes effect everywhere, not only on the next request.
        await revoke_all_sessions_for_user(user_id)
    return {"user_id": str(row.user_id), "status": row.status, "version": row.version}


@router.get("/users")
async def list_users(admin_id: AdminId) -> list[dict]:
    async with get_session_factory()() as session:
        rows = (await session.execute(select(User).order_by(User.display_name, User.email))).scalars().all()
    return [
        {"id": str(r.id), "email": r.email, "display_name": r.display_name, "status": r.status}
        for r in rows
    ]


@router.get("/plans")
async def list_plans(admin_id: AdminId) -> list[dict]:
    async with get_session_factory()() as session:
        rows = (await session.execute(select(Plan).order_by(Plan.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "billing_interval": r.billing_interval, "is_active": r.is_active} for r in rows]


@router.post("/plans", status_code=status.HTTP_201_CREATED)
async def create_plan(payload: PlatformPlanCreate, admin_id: AdminId) -> dict:
    async with get_session_factory()() as session:
        row = Plan(**payload.model_dump())
        session.add(row)
        try:
            await session.flush()
        except IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate plan code")
        await session.commit()
    return {"id": str(row.id), "code": row.code}


@router.get("/modules")
async def list_modules(admin_id: AdminId) -> list[dict]:
    async with get_session_factory()() as session:
        rows = (await session.execute(select(Module).order_by(Module.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "is_core": r.is_core} for r in rows]


@router.post("/modules", status_code=status.HTTP_201_CREATED)
async def create_module(payload: PlatformModuleCreate, admin_id: AdminId) -> dict:
    async with get_session_factory()() as session:
        row = Module(**payload.model_dump())
        session.add(row)
        try:
            await session.flush()
        except IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate module code")
        await session.commit()
    return {"id": str(row.id), "code": row.code}


@router.post("/plans/{plan_id}/modules", status_code=status.HTTP_201_CREATED)
async def link_plan_module(plan_id: uuid.UUID, payload: PlanModuleLink, admin_id: AdminId) -> dict:
    async with get_session_factory()() as session:
        if await session.get(Plan, plan_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
        row = PlanModule(plan_id=plan_id, module_id=payload.module_id, is_included=payload.is_included)
        session.add(row)
        try:
            await session.flush()
        except IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Module already linked or unknown module")
        await session.commit()
    return {"id": str(row.id), "plan_id": str(row.plan_id), "module_id": str(row.module_id)}
