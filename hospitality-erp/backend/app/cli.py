"""Management commands: python -m app.cli <command>.

`seed-demo` bootstraps a usable tenant (admin user, owner role with all API
permissions, a property with one unit, a rate plan, an accounting book and a
trial subscription) so the API and frontend can be used locally.
"""
import argparse
import asyncio
import calendar
import json
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select, text

from app.db import get_session_factory
from app.models.finance import AccountingBook, FinancialPeriod
from app.models.guests import GuestProfile
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    TenantMembershipRole,
    User,
    UserCredential,
)
from app.models.organization import Department, LegalEntity, Organization, Property, PropertyLegalEntity
from app.models.platform import Plan, PlatformAdmin, UsageMetric
from app.models.pms import AccommodationCategory, AccommodationUnit, Rate, RatePlan, RatePlanVersion
from app.models.tenancy import Subscription, Tenant
from app.permissions import API_PERMISSIONS
from app.services.auth import hash_password
from app.services.bootstrap import ensure_platform_admin
from app.services.modules import module_code_for
from app.settings import get_settings
from app.tenant_context import tenant_session


async def seed_demo(*, tenant_code: str, email: str, password: str) -> dict:
    now = datetime.now(timezone.utc)
    today = date.today()

    async with get_session_factory()() as session:
        existing = (await session.execute(select(Tenant.id).where(Tenant.code == tenant_code))).first()
        if existing is not None:
            raise SystemExit(f"Tenant {tenant_code!r} already exists")
        if (await session.execute(select(User.id).where(User.email == email.lower()))).first() is not None:
            raise SystemExit(f"User {email!r} already exists")

        tenant = Tenant(code=tenant_code, name="Demo Hospitality", region_code="eu-west", currency_code="EUR")
        session.add(tenant)
        await session.flush()
        user = User(email=email.strip().lower(), display_name="Demo Admin")
        session.add(user)
        await session.flush()
        session.add(
            UserCredential(
                user_id=user.id,
                password_hash=hash_password(password),
                password_changed_at=now,
            )
        )
        for code, event_type in (
            ("reservation_confirmed", "reservation.confirmed"),
            ("restaurant_order_completed", "restaurant.order.completed"),
            ("laundry_job_completed", "laundry.job.completed"),
        ):
            found = (await session.execute(select(UsageMetric.id).where(UsageMetric.event_type == event_type))).first()
            if found is None:
                session.add(UsageMetric(code=code, name=event_type, event_type=event_type, unit="event"))
        plan = (await session.execute(select(Plan).where(Plan.code == "demo"))).scalars().first()
        if plan is None:
            plan = Plan(code="demo", name="Demo Plan", billing_interval="monthly")
            session.add(plan)
            await session.flush()
        await session.commit()
        tenant_id, user_id, plan_id = tenant.id, user.id, plan.id

    async with tenant_session(tenant_id) as session:
        membership = TenantMembership(
            tenant_id=tenant_id, user_id=user_id, status="active", joined_at=now, created_by=user_id
        )
        session.add(membership)
        await session.flush()
        role = Role(tenant_id=tenant_id, code="owner", name="Owner", is_system=True, created_by=user_id)
        session.add(role)
        await session.flush()
        for code in API_PERMISSIONS:
            permission = (await session.execute(select(Permission).where(Permission.code == code))).scalars().first()
            if permission is None:
                permission = Permission(code=code, module_code=module_code_for(code))
                session.add(permission)
                await session.flush()
            session.add(
                RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission.id, created_by=user_id)
            )
        session.add(
            TenantMembershipRole(
                tenant_id=tenant_id, membership_id=membership.id, role_id=role.id, assigned_by=user_id, assigned_at=now
            )
        )
        session.add(
            Subscription(
                tenant_id=tenant_id,
                plan_id=plan_id,
                status="trial",
                billing_interval="monthly",
                base_amount=Decimal("0.0000"),
                currency_code="EUR",
                start_date=today,
                created_by=user_id,
            )
        )
        org = Organization(tenant_id=tenant_id, code="DEMO", name="Demo Group", organization_type="group", created_by=user_id)
        session.add(org)
        await session.flush()
        entity = LegalEntity(
            tenant_id=tenant_id, organization_id=org.id, code="DEMO-LE", legal_name="Demo Hospitality LLC", created_by=user_id
        )
        session.add(entity)
        await session.flush()
        prop = Property(
            tenant_id=tenant_id,
            organization_id=org.id,
            code="DEMO",
            name="Demo Hotel",
            property_type="hotel",
            status="active",
            created_by=user_id,
        )
        session.add(prop)
        await session.flush()
        session.add(
            PropertyLegalEntity(
                tenant_id=tenant_id,
                property_id=prop.id,
                legal_entity_id=entity.id,
                relationship_type="owned",
                is_primary=True,
                effective_from=today,
            )
        )
        session.add(
            Department(tenant_id=tenant_id, property_id=prop.id, code="FO", name="Front Office", department_type="front_office")
        )
        category = AccommodationCategory(
            tenant_id=tenant_id, property_id=prop.id, code="DLX", name="Deluxe Room", category_type="room", created_by=user_id
        )
        session.add(category)
        await session.flush()
        unit = AccommodationUnit(
            tenant_id=tenant_id,
            property_id=prop.id,
            accommodation_category_id=category.id,
            code="101",
            created_by=user_id,
        )
        session.add(unit)
        book = AccountingBook(
            tenant_id=tenant_id, legal_entity_id=entity.id, code="MAIN", name="Main Book", book_type="operational", created_by=user_id
        )
        session.add(book)
        await session.flush()
        session.add(
            FinancialPeriod(
                tenant_id=tenant_id,
                accounting_book_id=book.id,
                year=today.year,
                month=today.month,
                start_date=today.replace(day=1),
                end_date=date(today.year, today.month, calendar.monthrange(today.year, today.month)[1]),
            )
        )
        guest = GuestProfile(
            tenant_id=tenant_id, guest_type="individual", first_name="Demo", last_name="Guest", created_by=user_id
        )
        session.add(guest)
        rate_plan = RatePlan(tenant_id=tenant_id, property_id=prop.id, code="BAR", name="Best Available", created_by=user_id)
        session.add(rate_plan)
        await session.flush()
        version = RatePlanVersion(
            tenant_id=tenant_id,
            property_id=prop.id,
            rate_plan_id=rate_plan.id,
            version_no=1,
            effective_from=today.replace(day=1),
            status="active",
            created_by=user_id,
        )
        session.add(version)
        await session.flush()
        session.add(
            Rate(
                tenant_id=tenant_id,
                property_id=prop.id,
                rate_plan_version_id=version.id,
                accommodation_category_id=category.id,
                amount=Decimal("120.0000"),
            )
        )
        result = {
            "tenant_id": str(tenant_id),
            "tenant_code": tenant_code,
            "user_id": str(user_id),
            "email": email,
            "membership_id": str(membership.id),
            "property_id": str(prop.id),
            "category_id": str(category.id),
            "unit_id": str(unit.id),
            "guest_profile_id": str(guest.id),
            "rate_plan_id": str(rate_plan.id),
            "rate_plan_version_id": str(version.id),
            "accounting_book_id": str(book.id),
        }
    return result


async def create_platform_admin(
    *,
    email: str,
    password: str | None = None,
    display_name: str | None = None,
    tenant_code: str | None = None,
) -> dict:
    """Grant platform admin to a user, bootstrapping the user and tenant when needed.

    Shares the exact rules with the API startup bootstrap (app.services.bootstrap).
    """
    async with get_session_factory()() as session:
        try:
            result = await ensure_platform_admin(
                session,
                email=email,
                password=password,
                display_name=display_name,
                tenant_code=tenant_code,
            )
        except ValueError as exc:
            raise SystemExit(str(exc))
        await session.commit()
        return result


async def admin_status() -> dict:
    """Report platform admins and the configured tenant's memberships."""
    settings = get_settings()
    async with get_session_factory()() as session:
        rows = (
            await session.execute(
                select(PlatformAdmin, User).join(User, User.id == PlatformAdmin.user_id).order_by(User.email)
            )
        ).all()
        result: dict = {
            "tenant_code": settings.platform_admin_tenant_code,
            "tenant_exists": None,
            "platform_admins": [
                {"user_id": str(admin.user_id), "email": user.email, "status": admin.status} for admin, user in rows
            ],
            "memberships": [],
        }
        if settings.platform_admin_tenant_code:
            tenant = (
                await session.execute(select(Tenant).where(Tenant.code == settings.platform_admin_tenant_code))
            ).scalars().first()
            result["tenant_exists"] = tenant is not None
            if tenant is not None:
                await session.execute(text("SELECT set_config('app.tenant_id', :tid, true)"), {"tid": str(tenant.id)})
                memberships = (
                    await session.execute(select(TenantMembership).where(TenantMembership.tenant_id == tenant.id))
                ).scalars().all()
                result["memberships"] = [
                    {"membership_id": str(row.id), "user_id": str(row.user_id), "status": row.status}
                    for row in memberships
                ]
        return result


def export_openapi(output: str) -> None:
    from pathlib import Path as _Path

    from app.main import app

    spec = app.openapi()
    _Path(output).write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    openapi = subparsers.add_parser("export-openapi", help="write the OpenAPI schema to a file")
    openapi.add_argument("--output", default="../docs/openapi.json")
    seed = subparsers.add_parser("seed-demo", help="bootstrap a usable demo tenant")
    seed.add_argument("--tenant-code", default="demo")
    seed.add_argument("--email", default="demo@example.com")
    seed.add_argument("--password", default="demo-password")
    platform_admin = subparsers.add_parser(
        "create-platform-admin", help="grant platform admin, bootstrapping the user from .env when needed"
    )
    platform_admin.add_argument("--email", help="defaults to HOSPITALITY_PLATFORM_ADMIN_EMAIL")
    platform_admin.add_argument("--password", help="defaults to HOSPITALITY_PLATFORM_ADMIN_PASSWORD (only used to create a user)")
    platform_admin.add_argument("--display-name", help="defaults to HOSPITALITY_PLATFORM_ADMIN_DISPLAY_NAME")
    platform_admin.add_argument(
        "--tenant-code", help="tenant to ensure membership in (login requires one); defaults to HOSPITALITY_PLATFORM_ADMIN_TENANT_CODE"
    )
    subparsers.add_parser("admin-status", help="report platform admins and memberships as JSON")
    args = parser.parse_args(argv)

    if args.command == "seed-demo":
        result = asyncio.run(seed_demo(tenant_code=args.tenant_code, email=args.email, password=args.password))
        print(json.dumps(result, indent=2))
    elif args.command == "create-platform-admin":
        settings = get_settings()
        email = args.email or settings.platform_admin_email
        if not email:
            parser.error("--email or HOSPITALITY_PLATFORM_ADMIN_EMAIL is required")
        result = asyncio.run(
            create_platform_admin(
                email=email,
                password=args.password or settings.platform_admin_password,
                display_name=args.display_name or settings.platform_admin_display_name,
                tenant_code=args.tenant_code or settings.platform_admin_tenant_code,
            )
        )
        print(json.dumps(result, indent=2))
    elif args.command == "admin-status":
        print(json.dumps(asyncio.run(admin_status()), indent=2))
    elif args.command == "export-openapi":
        export_openapi(args.output)
        print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
