"""FastAPI application factory."""
import asyncio
import logging
import uuid
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.audit import router as audit_router
from app.api.finance import router as finance_router
from app.api.guests import router as guests_router
from app.api.hr import router as hr_router
from app.api.integrations import router as integrations_router
from app.api.website_booking import admin_router as website_booking_admin_router, public_router as website_booking_public_router
from app.api.channel_connectors import router as channel_connectors_router
from app.api.inventory import router as inventory_router
from app.api.laundry import router as laundry_router
from app.api.operations import router as operations_router
from app.api.organization import router as organization_router
from app.api.payroll import router as payroll_router
from app.api.platform import router as platform_router
from app.api.pms import router as pms_router
from app.api.pms_layout import router as pms_layout_router
from app.api.pos import router as pos_router
from app.api.procurement import router as procurement_router
from app.api.reporting import router as reporting_router
from app.api.restaurant import router as restaurant_router
from app.api.subscription import router as subscription_router
from app.concurrency import VersionConflict, ensure_version
from app.db import dispose_engine, get_session_factory
from app.dependencies import (
    TenantPrincipal,
    get_department_scope,
    get_principal,
    get_tenant_session,
    require_permission,
)
from app.error_monitoring import init_error_monitoring
from app.errors import (
    database_unavailable_handler,
    http_exception_handler,
    stale_data_handler,
    unhandled_exception_handler,
    validation_exception_handler,
    version_conflict_handler,
)
from app.health import check_database, check_redis
from app.logging_config import configure_logging
from app.middleware import body_size_limit_middleware, request_id_middleware, security_headers_middleware
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    TenantMembershipRole,
    User,
)
from app.models.tenancy import TenantSetting
from app.monitoring import collect_metrics, evaluate_alerts
from app.pagination import Page, pagination
from app.rate_limit import rate_limit
from app.schemas.access import (
    AcceptInvitationRequest,
    AcceptInvitationResponse,
    InvitationCreate,
    InvitationCreated,
    MembershipRoleUpdate,
    MembershipStatusUpdate,
    PasswordReset,
    RoleCreate,
    RolePermissionsUpdate,
    RoleUpdate,
    SettingValue,
    UserCreate,
    UserUpdate,
)
from app.schemas.auth import ChangePasswordRequest, LoginRequest, LoginResponse, RefreshRequest, SwitchTenantRequest
from app.services.access_admin import (
    assign_membership_roles,
    create_role,
    create_tenant_user,
    get_role,
    get_tenant_user,
    list_invitations,
    list_memberships,
    list_permissions,
    reset_user_password,
    revoke_invitation,
    set_membership_status,
    set_role_permissions,
    tenant_user_stats,
    update_role,
    update_tenant_user,
)
from app.services.audit import record_audit
from app.services.auth import (
    InvalidPassword,
    authenticate,
    change_password,
    create_session,
    list_user_tenants,
    resolve_refresh_token,
    revoke_all_sessions_for_user,
    revoke_session,
    rotate_refresh_token,
)
from app.services.authorization import effective_permissions
from app.services.bootstrap import bootstrap_from_settings, bootstrap_status, reconcile_permission_catalog
from app.services.invitations import (
    InvitationEmailMismatch,
    InvitationExpired,
    InvitationNotFound,
    accept_invitation,
    create_invitation,
)
from app.services.tokens import create_access_token
from app.settings import get_settings
from app.startup import check_security_methods, verify_migrations, wait_for_database
from app.tenant_context import tenant_session

logger = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    # A configured method that was never registered must stop the service.
    check_security_methods()
    deferred: asyncio.Task | None = None
    # Wait for the database with backoff, then refuse to serve on stale schema.
    if await wait_for_database():
        await verify_migrations()
        await reconcile_permission_catalog()
        # First run: create the platform admin configured in .env, if missing.
        await bootstrap_from_settings()
    elif get_settings().environment != "local":
        # The database can come up after boot (seen in deployment logs). Keep
        # checking instead of serving against an unknown schema forever.
        logger.warning("Database unavailable at startup; migrations and bootstrap will be checked in the background.")
        deferred = asyncio.create_task(_retry_startup_checks())
    try:
        yield
    finally:
        if deferred is not None:
            deferred.cancel()
            with suppress(asyncio.CancelledError):
                await deferred
        # Close pooled connections instead of leaving them to the OS.
        await dispose_engine()


async def _retry_startup_checks() -> None:
    """Run the migration/bootstrap checks once the database becomes reachable."""
    delay = 1.0
    while True:
        await asyncio.sleep(delay)
        try:
            if await wait_for_database():
                await verify_migrations()
                await reconcile_permission_catalog()
                await bootstrap_from_settings()
                return
        except Exception:  # noqa: BLE001 - retried until an operator fixes it
            logger.exception("Deferred startup checks failed; retrying in %.0fs", delay)
        delay = min(delay * 2, 60.0)


def create_app() -> FastAPI:
    # Validate configuration before wiring anything: an invalid .env must stop
    # the service at startup with a readable message, not at the first request.
    settings = get_settings()
    configure_logging()
    init_error_monitoring()
    app = FastAPI(
        title="Hospitality Management ERP",
        version="0.1.0",
        docs_url="/api/v1/docs",
        openapi_url="/api/v1/openapi.json",
        lifespan=_lifespan,
    )
    app.middleware("http")(body_size_limit_middleware)
    app.middleware("http")(request_id_middleware)
    # Outermost: even early rejections get the browser security headers.
    app.middleware("http")(security_headers_middleware)
    if settings.cors_origins:
        from fastapi.middleware.cors import CORSMiddleware

        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(VersionConflict, version_conflict_handler)
    app.add_exception_handler(StaleDataError, stale_data_handler)
    app.add_exception_handler(OperationalError, database_unavailable_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
    app.include_router(organization_router)
    app.include_router(pms_router)
    app.include_router(pms_layout_router)
    app.include_router(pos_router)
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
    app.include_router(website_booking_admin_router)
    app.include_router(website_booking_public_router)
    app.include_router(channel_connectors_router)
    app.include_router(integrations_router)

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/live", tags=["system"])
    async def health_live() -> dict[str, str]:
        """Process liveness: no external dependency is touched."""
        return {"status": "alive"}

    @app.get("/health/ready", tags=["system"])
    async def health_ready(response: Response) -> dict[str, object]:
        """Readiness: the process can serve traffic only if its dependencies answer."""
        checks = {"database": await check_database(), "redis": await check_redis()}
        ready = all(checks.values())
        if not ready:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "ready" if ready else "not_ready", "checks": checks, "bootstrap": bootstrap_status()}

    @app.get("/metrics", tags=["system"])
    async def metrics() -> dict:
        """Saturation snapshot with threshold alerts (JSON, for scrapers and humans)."""
        snapshot = await collect_metrics()
        alerts = evaluate_alerts(snapshot)
        for alert in alerts:
            logger.warning("System alert: %s", alert)
        return {**snapshot, "alerts": alerts, "status": "degraded" if alerts else "ok"}

    @app.post(
        "/api/v1/auth/login",
        response_model=LoginResponse,
        tags=["auth"],
        dependencies=[Depends(rate_limit("login", settings.rate_limit_login_attempts))],
    )
    async def login(payload: LoginRequest, request: Request) -> LoginResponse:
        now = datetime.now(timezone.utc)
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        # One connection and one transaction for the whole login: after the
        # global credential check we switch the same transaction to the tenant
        # context instead of opening a second session.
        async with get_session_factory()() as session:
            user = await authenticate(session, email=payload.email, password=payload.password)
            tenant = (
                await session.execute(
                    text("SELECT id, name FROM tenancy.tenant WHERE code = :code AND status <> 'cancelled'"),
                    {"code": payload.tenant_code},
                )
            ).first()
            if tenant is not None:
                await session.execute(
                    text("SELECT set_config('app.tenant_id', :tid, true)"), {"tid": str(tenant.id)}
                )

            if user is None:
                credential = (
                    await session.execute(
                        text(
                            "SELECT uc.locked_until FROM identity.user_credential uc "
                            "JOIN identity.user u ON u.id = uc.user_id "
                            "WHERE lower(u.email) = :email"
                        ),
                        {"email": payload.email.strip().lower()},
                    )
                ).first()
                locked = (
                    credential is not None
                    and credential.locked_until is not None
                    and credential.locked_until > now
                )
                if tenant is not None:
                    # Best-effort audit in a savepoint: it must never turn a
                    # 401 into a 500 or discard the lockout counter.
                    try:
                        async with session.begin_nested():
                            await record_audit(
                                session,
                                tenant_id=tenant.id,
                                action_code="auth.login.locked" if locked else "auth.login.failed",
                                resource_type="user_session",
                                result="failure",
                                details={
                                    "email": payload.email.strip().lower(),
                                    "ip_address": ip_address,
                                },
                            )
                    except Exception as exc:  # noqa: BLE001 - best-effort audit
                        logger.warning("Could not record failed login (%s)", type(exc).__name__)
                else:
                    logger.warning("Failed login for unknown tenant code %r", payload.tenant_code)
                await session.commit()
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

            if tenant is None:
                await session.commit()
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials or tenant"
                )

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
                await session.commit()
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, detail="No active membership in this tenant"
                )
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
            await session.commit()

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=get_settings().access_token_minutes * 60,
            tenant_id=tenant.id,
            membership_id=membership_id,
        )

    @app.post(
        "/api/v1/auth/refresh",
        response_model=LoginResponse,
        tags=["auth"],
        dependencies=[Depends(rate_limit("refresh", settings.rate_limit_refresh_attempts))],
    )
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
        response: LoginResponse | None = None
        async with tenant_session(tenant_id) as session:
            row, _ = await resolve_refresh_token(session, payload.refresh_token)
            if row is not None:
                new_refresh = await rotate_refresh_token(session, row)
                access_token, jti = create_access_token(
                    user_id=row.user_id,
                    tenant_id=row.tenant_id,
                    membership_id=row.membership_id,
                    session_id=row.id,
                )
                row.access_token_jti = jti
                row.last_seen_at = datetime.now(timezone.utc)
                response = LoginResponse(
                    access_token=access_token,
                    refresh_token=new_refresh,
                    expires_in=get_settings().access_token_minutes * 60,
                    tenant_id=row.tenant_id,
                    membership_id=row.membership_id,
                )
        # Raised outside the context so a detected reuse still commits its revocation.
        if response is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
        return response

    @app.post("/api/v1/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"])
    async def logout(
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> None:
        if principal.session_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bearer session required")
        await revoke_session(session, principal.session_id)

    @app.post("/api/v1/auth/change-password", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"])
    async def change_password_endpoint(
        payload: ChangePasswordRequest,
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
    ) -> None:
        async with get_session_factory()() as session:
            try:
                await change_password(
                    session,
                    user_id=principal.user_id,
                    current_password=payload.current_password,
                    new_password=payload.new_password,
                )
            except InvalidPassword:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
            except ValueError as exc:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
            await session.commit()
        # A password change invalidates every existing session, in every tenant.
        await revoke_all_sessions_for_user(principal.user_id)

    @app.get("/api/v1/auth/my-tenants", tags=["auth"])
    async def my_tenants(
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
    ) -> list[dict]:
        """Tenants this user can switch to (active memberships only)."""
        return await list_user_tenants(principal.user_id)

    @app.post("/api/v1/auth/switch-tenant", response_model=LoginResponse, tags=["auth"])
    async def switch_tenant(
        payload: SwitchTenantRequest,
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> LoginResponse:
        """Open a fresh session in another tenant and revoke the previous one."""
        if payload.tenant_id == principal.tenant_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already in that tenant")
        async with tenant_session(payload.tenant_id) as target:
            membership_id = (
                await target.execute(
                    text(
                        "SELECT id FROM identity.tenant_membership "
                        "WHERE user_id = :user_id AND tenant_id = :tenant_id AND status = 'active'"
                    ),
                    {"user_id": principal.user_id, "tenant_id": payload.tenant_id},
                )
            ).scalar_one_or_none()
            if membership_id is None:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, detail="No active membership in that tenant"
                )
            row, refresh_token = await create_session(
                target,
                tenant_id=payload.tenant_id,
                membership_id=membership_id,
                user_id=principal.user_id,
            )
            access_token, jti = create_access_token(
                user_id=principal.user_id,
                tenant_id=payload.tenant_id,
                membership_id=membership_id,
                session_id=row.id,
            )
            row.access_token_jti = jti
            await target.flush()
        if principal.session_id is not None:
            # The old tenant session must not outlive the switch.
            await revoke_session(session, principal.session_id)
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=get_settings().access_token_minutes * 60,
            tenant_id=payload.tenant_id,
            membership_id=membership_id,
        )

    @app.get("/api/v1/search", tags=["search"])
    async def global_search(
        q: str,
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        types: str | None = None,
    ) -> list[dict]:
        """Global search across reservations, guest profiles, folios, and orders.
        Results are tenant-scoped and permission-filtered."""
        if not q or len(q.strip()) < 2:
            return []

        query = f"%{q.strip()}%"
        results = []
        type_filter = set(types.split(",")) if types else None
        granted = await effective_permissions(session, principal.membership_id)

        # Search reservations (if user has pms.reservation.read)
        if (type_filter is None or "reservations" in type_filter) and "pms.reservation.read" in granted:
            try:
                reservations = (
                    await session.execute(
                        text(
                            """
                            SELECT id, code, guest_name, status_code, check_in_date, check_out_date
                            FROM pms.reservation
                            WHERE tenant_id = :tenant_id
                            AND (code ILIKE :q OR guest_name ILIKE :q)
                            ORDER BY check_in_date DESC
                            LIMIT 10
                            """
                        ),
                        {"tenant_id": principal.tenant_id, "q": query},
                    )
                ).fetchall()
                for row in reservations:
                    results.append({
                        "type": "reservation",
                        "id": str(row.id),
                        "label": f"{row.code} · {row.guest_name}",
                        "sublabel": f"{row.status_code} · {row.check_in_date}",
                        "url": f"#reservations?reservation={row.id}",
                    })
            except Exception:
                pass  # Silently skip if permission denied

        # Search guest profiles (if user has guests.profile.read)
        if (type_filter is None or "guests" in type_filter) and "guests.profile.read" in granted:
            try:
                guests = (
                    await session.execute(
                        text(
                            """
                            SELECT id, display_name, email, phone
                            FROM guests.guest_profile
                            WHERE tenant_id = :tenant_id
                            AND (display_name ILIKE :q OR email ILIKE :q OR phone ILIKE :q)
                            ORDER BY display_name
                            LIMIT 10
                            """
                        ),
                        {"tenant_id": principal.tenant_id, "q": query},
                    )
                ).fetchall()
                for row in guests:
                    results.append({
                        "type": "guest",
                        "id": str(row.id),
                        "label": row.display_name,
                        "sublabel": row.email or row.phone or "",
                        "url": f"#guests?guest={row.id}",
                    })
            except Exception:
                pass

        # Search folios (if user has guests.folio.read)
        if (type_filter is None or "folios" in type_filter) and "guests.folio.read" in granted:
            try:
                folios = (
                    await session.execute(
                        text(
                            """
                            SELECT f.id, f.code, g.display_name as guest_name, f.status, f.balance
                            FROM guests.folio f
                            JOIN guests.guest_profile g ON g.id = f.guest_profile_id
                            WHERE f.tenant_id = :tenant_id
                            AND (f.code ILIKE :q OR g.display_name ILIKE :q)
                            ORDER BY f.opened_at DESC
                            LIMIT 10
                            """
                        ),
                        {"tenant_id": principal.tenant_id, "q": query},
                    )
                ).fetchall()
                for row in folios:
                    results.append({
                        "type": "folio",
                        "id": str(row.id),
                        "label": f"{row.code} · {row.guest_name}",
                        "sublabel": f"{row.status} · Balance: {row.balance}",
                        "url": f"#folio?folio={row.id}",
                    })
            except Exception:
                pass

        return results[:20]  # Limit total results

    @app.post(
        "/api/v1/auth/accept-invitation",
        response_model=AcceptInvitationResponse,
        tags=["auth"],
        dependencies=[Depends(rate_limit("accept-invitation", settings.rate_limit_invitation_attempts))],
    )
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
            ensure_version(row, payload.version)
            row.value = payload.value
        await session.flush()
        return {"key": row.key, "value": row.value, "version": row.version}

    @app.get("/api/v1/tenant-settings", tags=["tenancy"])
    async def list_tenant_settings(
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[dict]:
        rows = (await session.execute(select(TenantSetting).order_by(TenantSetting.key))).scalars().all()
        return [{"key": row.key, "value": row.value, "version": row.version} for row in rows]

    @app.get("/api/v1/me/permissions", tags=["identity"])
    async def list_my_permissions(
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> list[str]:
        return sorted(await effective_permissions(session, principal.membership_id))

    @app.get("/api/v1/roles/{role_id}", tags=["identity"])
    async def get_role_endpoint(
        role_id: uuid.UUID,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.role.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        try:
            role, permission_ids = await get_role(session, tenant_id=principal.tenant_id, role_id=role_id)
        except LookupError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
        return {
            "id": str(role.id),
            "code": role.code,
            "name": role.name,
            "status": role.status,
            "permission_ids": [str(item) for item in permission_ids],
        }

    @app.get("/api/v1/roles", tags=["identity"])
    async def list_roles(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.role.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        page: Annotated[Page, Depends(pagination(default_limit=500))],
    ) -> list[dict]:
        rows = (
            await session.execute(
                select(Role).order_by(Role.code, Role.id).limit(page.limit).offset(page.offset)
            )
        ).scalars().all()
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

    @app.put("/api/v1/roles/{role_id}/permissions", tags=["identity"])
    async def set_role_permissions_endpoint(
        role_id: uuid.UUID,
        payload: RolePermissionsUpdate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.role.update"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        requested = set(
            (
                await session.execute(select(Permission.code).where(Permission.id.in_(payload.permission_ids)))
            ).scalars().all()
        )
        mine = set(await effective_permissions(session, principal.membership_id))
        if not requested <= mine:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot grant permissions you do not have",
            )
        try:
            granted = await set_role_permissions(
                session,
                tenant_id=principal.tenant_id,
                role_id=role_id,
                permission_ids=payload.permission_ids,
                actor_id=principal.user_id,
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        return {"role_id": str(role_id), "permission_ids": [str(item) for item in granted]}

    @app.put("/api/v1/roles/{role_id}", tags=["identity"])
    async def update_role_endpoint(
        role_id: uuid.UUID,
        payload: RoleUpdate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.role.update"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        try:
            role = await update_role(
                session,
                tenant_id=principal.tenant_id,
                role_id=role_id,
                name=payload.name,
                description=payload.description,
                status_value=payload.status,
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        return {
            "id": str(role.id),
            "code": role.code,
            "name": role.name,
            "description": role.description,
            "status": role.status,
        }

    @app.get("/api/v1/permissions", tags=["identity"])
    async def list_permissions_endpoint(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.permission.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        page: Annotated[Page, Depends(pagination(default_limit=500))],
    ) -> list[dict]:
        rows = await list_permissions(session, limit=page.limit, offset=page.offset)
        return [{"id": str(row.id), "code": row.code, "module_code": row.module_code} for row in rows]

    @app.get("/api/v1/memberships", tags=["identity"])
    async def list_memberships_endpoint(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        page: Annotated[Page, Depends(pagination(default_limit=500))],
        scope: Annotated[uuid.UUID | None, Depends(get_department_scope)] = None,
    ) -> list[dict]:
        rows = await list_memberships(session, department_id=scope, limit=page.limit, offset=page.offset)
        user_ids = [row.user_id for row in rows]
        users = (
            {
                user.id: user
                for user in (await session.execute(select(User).where(User.id.in_(user_ids)))).scalars()
            }
            if user_ids
            else {}
        )
        role_rows = (
            await session.execute(
                select(TenantMembershipRole.membership_id, Role.code)
                .join(Role, Role.id == TenantMembershipRole.role_id)
                .where(TenantMembershipRole.status == "active")
            )
        ).all()
        roles_by_membership: dict[uuid.UUID, list[str]] = {}
        for row_membership_id, role_code in role_rows:
            roles_by_membership.setdefault(row_membership_id, []).append(role_code)
        return [
            {
                "id": str(row.id),
                "user_id": str(row.user_id),
                "email": users[row.user_id].email if row.user_id in users else None,
                "display_name": users[row.user_id].display_name if row.user_id in users else None,
                "status": row.status,
                "department_id": str(row.department_id) if row.department_id else None,
                "job_title": row.job_title,
                "role_codes": sorted(roles_by_membership.get(row.id, [])),
            }
            for row in rows
        ]

    @app.put("/api/v1/memberships/{membership_id}/roles", tags=["identity"])
    async def set_membership_roles(
        membership_id: uuid.UUID,
        payload: MembershipRoleUpdate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership_role.assign"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        scope: Annotated[uuid.UUID | None, Depends(get_department_scope)] = None,
    ) -> list[dict]:
        membership = await session.get(TenantMembership, membership_id)
        if membership is None or (scope is not None and membership.department_id != scope):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found")
        ensure_version(membership, payload.version)
        # Never grant a role carrying permissions the assigner does not hold.
        requested = set(
            (
                await session.execute(
                    select(Permission.code)
                    .join(RolePermission, RolePermission.permission_id == Permission.id)
                    .where(RolePermission.role_id.in_(payload.role_ids))
                )
            ).scalars().all()
        )
        mine = set(await effective_permissions(session, principal.membership_id))
        if not requested <= mine:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot assign a role with permissions you do not have",
            )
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

    @app.put("/api/v1/memberships/{membership_id}/status", tags=["identity"])
    async def set_membership_status_endpoint(
        membership_id: uuid.UUID,
        payload: MembershipStatusUpdate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership.deactivate"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        scope: Annotated[uuid.UUID | None, Depends(get_department_scope)] = None,
    ) -> dict:
        try:
            membership, revoked = await set_membership_status(
                session,
                tenant_id=principal.tenant_id,
                membership_id=membership_id,
                status_value=payload.status,
                actor_id=principal.user_id,
                scope_department_id=scope,
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        return {"id": str(membership.id), "status": membership.status, "revoked_sessions": revoked}

    @app.post("/api/v1/users", status_code=status.HTTP_201_CREATED, tags=["identity"])
    async def create_user_endpoint(
        payload: UserCreate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.user.create"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        try:
            return await create_tenant_user(
                session,
                tenant_id=principal.tenant_id,
                actor_id=principal.user_id,
                **payload.model_dump(),
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        except IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A user with this email already exists")

    @app.get("/api/v1/users/stats", tags=["identity"])
    async def user_stats_endpoint(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.user.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        return await tenant_user_stats(session)

    @app.get("/api/v1/users/{membership_id}", tags=["identity"])
    async def get_user_endpoint(
        membership_id: uuid.UUID,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.user.read"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        scope: Annotated[uuid.UUID | None, Depends(get_department_scope)] = None,
    ) -> dict:
        try:
            return await get_tenant_user(
                session, tenant_id=principal.tenant_id, membership_id=membership_id, scope_department_id=scope
            )
        except LookupError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    @app.put("/api/v1/users/{membership_id}", tags=["identity"])
    async def update_user_endpoint(
        membership_id: uuid.UUID,
        payload: UserUpdate,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.user.update"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        scope: Annotated[uuid.UUID | None, Depends(get_department_scope)] = None,
    ) -> dict:
        try:
            return await update_tenant_user(
                session,
                tenant_id=principal.tenant_id,
                membership_id=membership_id,
                scope_department_id=scope,
                display_name=payload.display_name,
                department_id=payload.department_id,
                job_title=payload.job_title,
                actor_id=principal.user_id,
            )
        except LookupError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))

    @app.post("/api/v1/users/{membership_id}/reset-password", tags=["identity"])
    async def reset_password_endpoint(
        membership_id: uuid.UUID,
        payload: PasswordReset,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.user.reset_password"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        scope: Annotated[uuid.UUID | None, Depends(get_department_scope)] = None,
    ) -> dict:
        try:
            revoked = await reset_user_password(
                session,
                tenant_id=principal.tenant_id,
                membership_id=membership_id,
                new_password=payload.new_password,
                actor_id=principal.user_id,
                scope_department_id=scope,
            )
        except LookupError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
        return {"revoked_sessions": revoked, "must_change_password": True}

    @app.get("/api/v1/memberships/invitations", tags=["identity"])
    async def list_invitations_endpoint(
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership.invite"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
        status_value: str | None = "pending",
    ) -> list[dict]:
        rows = await list_invitations(session, status_value=status_value)
        return [
            {
                "id": str(row.id),
                "email": row.email,
                "status": row.status,
                "expires_at": row.expires_at.isoformat(),
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]

    @app.post("/api/v1/memberships/invitations/{invitation_id}/revoke", tags=["identity"])
    async def revoke_invitation_endpoint(
        invitation_id: uuid.UUID,
        principal: Annotated[TenantPrincipal, Depends(require_permission("identity.membership.invite"))],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> dict:
        try:
            row = await revoke_invitation(
                session, tenant_id=principal.tenant_id, invitation_id=invitation_id, actor_id=principal.user_id
            )
        except LookupError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invitation not found")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        return {"id": str(row.id), "status": row.status}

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
