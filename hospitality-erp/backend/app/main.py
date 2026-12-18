"""FastAPI application factory."""
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.audit import router as audit_router
from app.api.finance import router as finance_router
from app.api.guests import router as guests_router
from app.api.hr import router as hr_router
from app.api.integrations import router as integrations_router
from app.api.inventory import router as inventory_router
from app.api.laundry import router as laundry_router
from app.api.operations import router as operations_router
from app.api.organization import router as organization_router
from app.api.payroll import router as payroll_router
from app.api.platform import router as platform_router
from app.api.pms import router as pms_router
from app.api.procurement import router as procurement_router
from app.api.reporting import router as reporting_router
from app.api.restaurant import router as restaurant_router
from app.api.subscription import router as subscription_router
from app.db import get_session_factory
from app.dependencies import TenantPrincipal, get_principal, get_tenant_session, require_permission
from app.models.identity import Role
from app.models.tenancy import TenantSetting
from app.schemas.access import (
    AcceptInvitationRequest,
    AcceptInvitationResponse,
    InvitationCreate,
    InvitationCreated,
    MembershipRoleUpdate,
    RoleCreate,
    SettingValue,
)
from app.schemas.auth import LoginRequest, LoginResponse, RefreshRequest
from app.services.access_admin import (
    assign_membership_roles,
    create_role,
    list_memberships,
    list_permissions,
)
from app.services.auth import (
    authenticate,
    create_session,
    find_session_by_refresh_token,
    revoke_session,
    rotate_refresh_token,
)
from app.services.authorization import effective_permissions
from app.services.invitations import (
    InvitationEmailMismatch,
    InvitationExpired,
    InvitationNotFound,
    accept_invitation,
    create_invitation,
)
from app.services.tokens import create_access_token
from app.settings import get_settings
from app.tenant_context import tenant_session


def create_app() -> FastAPI:
    app = FastAPI(
        title="Hospitality Management ERP",
        version="0.1.0",
        docs_url="/api/v1/docs",
        openapi_url="/api/v1/openapi.json",
    )
    app.include_router(organization_router)
    app.include_router(pms_router)
    app.include_router(guests_router)
    app.include_router(reporting_router)
    app.include_router(restaurant_router)
    app.include_router(inventory_router)
    app.include_router(procurement_router)
    app.include_router(operations_router)
    app.include_router(payroll_router)
    app.include_router(finance_router)
    app.include_router(laundry_router)
    app.include_router(subscription_router)
    app.include_router(audit_router)
    app.include_router(hr_router)
    app.include_router(platform_router)
    app.include_router(integrations_router)

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/v1/auth/login", response_model=LoginResponse, tags=["auth"])
    async def login(payload: LoginRequest, request: Request) -> LoginResponse:
        async with get_session_factory()() as session:
            user = await authenticate(session, email=payload.email, password=payload.password)
            if user is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
            tenant = (
                await session.execute(
                    text("SELECT id, name FROM tenancy.tenant WHERE code = :code AND status <> 'cancelled'"),
                    {"code": payload.tenant_code},
                )
            ).first()
            await session.commit()

        if tenant is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials or tenant")

        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        async with tenant_session(tenant.id) as session:
            membership_id = (
                await session.execute(
                    text(
                        "SELECT id FROM identity.tenant_membership "
                        "WHERE user_id = :user_id AND tenant_id = :tenant_id AND status = 'active'"
                    ),
                    {"user_id": user.id, "tenant_id": tenant.id},
                )
            ).scalar_one_or_none()
            if membership_id is None:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No active membership in this tenant")
            row, refresh_token = await create_session(
                session,
                tenant_id=tenant.id,
                membership_id=membership_id,
                user_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
            )
            access_token, jti = create_access_token(
                user_id=user.id,
                tenant_id=tenant.id,
                membership_id=membership_id,
                session_id=row.id,
            )
            row.access_token_jti = jti
            await session.flush()

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=get_settings().access_token_minutes * 60,
            tenant_id=tenant.id,
            membership_id=membership_id,
        )

    @app.post("/api/v1/auth/refresh", response_model=LoginResponse, tags=["auth"])
    async def refresh(payload: RefreshRequest) -> LoginResponse:
        async with get_session_factory()() as session:
            tenant_id = (
                await session.execute(
                    text("SELECT id FROM tenancy.tenant WHERE code = :code AND status <> 'cancelled'"),
                    {"code": payload.tenant_code},
                )
            ).scalar_one_or_none()
        if tenant_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh request")
        async with tenant_session(tenant_id) as session:
            row = await find_session_by_refresh_token(session, payload.refresh_token)
            if row is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
            new_refresh = await rotate_refresh_token(session, row)
            access_token, jti = create_access_token(
                user_id=row.user_id,
                tenant_id=row.tenant_id,
                membership_id=row.membership_id,
                session_id=row.id,
            )
            row.access_token_jti = jti
            row.last_seen_at = datetime.now(timezone.utc)
            return LoginResponse(
                access_token=access_token,
                refresh_token=new_refresh,
                expires_in=get_settings().access_token_minutes * 60,
                tenant_id=row.tenant_id,
                membership_id=row.membership_id,
            )

    @app.post("/api/v1/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"])
    async def logout(
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> None:
        if principal.session_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bearer session required")
        await revoke_session(session, principal.session_id)

    @app.post("/api/v1/auth/accept-invitation", response_model=AcceptInvitationResponse, tags=["auth"])
    async def accept_invitation_endpoint(payload: AcceptInvitationRequest) -> AcceptInvitationResponse:
        async with get_session_factory()() as session:
            user = await authenticate(session, email=payload.email, password=payload.password)
            if user is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
            tenant_id = (
                await session.execute(
                    text("SELECT id FROM tenancy.tenant WHERE code = :code AND status <> 'cancelled'"),
                    {"code": payload.tenant_code},
                )
            ).scalar_one_or_none()
            await session.commit()
        if tenant_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials or tenant")
        async with tenant_session(tenant_id) as session:
            try:
                membership = await accept_invitation(session, token=payload.token, user_id=user.id)
            except InvitationEmailMismatch:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invitation email does not match user")
            except InvitationExpired:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invitation expired")
            except InvitationNotFound:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invitation not found or not pending")
        return AcceptInvitationResponse(tenant_id=tenant_id, membership_id=membership.id, email=user.email)

    @app.put("/api/v1/tenant-settings/{key}", tags=["tenancy"])
    async def set_tenant_setting(
        key: str,
        payload: SettingValue,
        principal: Annotated[TenantPrincipal, Depends(require_permission("tenancy.setting.update"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        row = (
            await session.execute(
                select(TenantSetting).where(TenantSetting.tenant_id == principal.tenant_id, TenantSetting.key == key)
            )
        ).scalar_one_or_none()
        if row is None:
            row = TenantSetting(tenant_id=principal.tenant_id, key=key, value=payload.value)
            session.add(row)
        else:
            row.value = payload.value
        await session.flush()
        return {"key": row.key, "value": row.value}

    @app.get("/api/v1/tenant-settings", tags=["tenancy"])
    async def list_tenant_settings(
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[dict]:
        rows = (await session.execute(select(TenantSetting).order_by(TenantSetting.key))).scalars().all()
        return [{"key": row.key, "value": row.value} for row in rows]

    @app.get("/api/v1/me/permissions", tags=["identity"])
    async def list_my_permissions(
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[str]:
        return sorted(await effective_permissions(session, principal.membership_id))

    @app.get("/api/v1/roles", tags=["identity"])
    async def list_roles(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.role.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[dict]:
        rows = (await session.execute(select(Role).order_by(Role.code))).scalars().all()
        return [{"id": str(row.id), "code": row.code, "name": row.name, "status": row.status} for row in rows]

    @app.post("/api/v1/roles", status_code=status.HTTP_201_CREATED, tags=["identity"])
    async def create_role_endpoint(
        payload: RoleCreate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.role.create"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        exists = (
            await session.execute(select(Role.id).where(Role.tenant_id == principal.tenant_id, Role.code == payload.code))
        ).first()
        if exists is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role code already exists")
        role = await create_role(
            session,
            tenant_id=principal.tenant_id,
            code=payload.code,
            name=payload.name,
            description=payload.description,
            created_by=principal.user_id,
        )
        return {"id": str(role.id), "code": role.code, "name": role.name, "status": role.status}

    @app.get("/api/v1/permissions", tags=["identity"])
    async def list_permissions_endpoint(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.permission.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[dict]:
        rows = await list_permissions(session)
        return [{"id": str(row.id), "code": row.code, "module_code": row.module_code} for row in rows]

    @app.get("/api/v1/memberships", tags=["identity"])
    async def list_memberships_endpoint(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[dict]:
        rows = await list_memberships(session)
        return [{"id": str(row.id), "user_id": str(row.user_id), "status": row.status} for row in rows]

    @app.put("/api/v1/memberships/{membership_id}/roles", tags=["identity"])
    async def set_membership_roles(
        membership_id: uuid.UUID,
        payload: MembershipRoleUpdate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership_role.assign"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[dict]:
        try:
            rows = await assign_membership_roles(
                session,
                tenant_id=principal.tenant_id,
                membership_id=membership_id,
                role_ids=payload.role_ids,
                assigned_by=principal.user_id,
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found")
        except ValueError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Unknown role for tenant")
        return [{"role_id": str(row.role_id), "status": row.status} for row in rows]

    @app.post("/api/v1/memberships/invitations", status_code=status.HTTP_201_CREATED, tags=["identity"])
    async def invite_member(
        payload: InvitationCreate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership.invite"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> InvitationCreated:
        try:
            invitation, token = await create_invitation(
                session,
                tenant_id=principal.tenant_id,
                email=payload.email,
                initial_role_id=payload.initial_role_id,
                created_by=principal.user_id,
            )
        except IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Pending invitation already exists")
        return InvitationCreated(invitation_id=invitation.id, token=token, expires_at=invitation.expires_at)

    return app


app = create_app()
