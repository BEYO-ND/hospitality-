"""Management commands: python -m app.cli <command>.

`seed-demo` bootstraps a usable tenant (admin user, owner role with all API
permissions, a property with one unit, a rate plan, an accounting book and a
trial subscription) so the API and frontend can be used locally.
"""
import argparse
import asyncio
import json

from sqlalchemy import select, text

from app.db import get_session_factory
from app.models.identity import (
    TenantMembership,
    User,
)
from app.models.platform import PlatformAdmin
from app.models.tenancy import Tenant
from app.services.bootstrap import ensure_platform_admin
from app.services.demo_seed import seed_demo
from app.settings import get_settings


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
