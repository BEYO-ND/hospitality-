"""Versioned, idempotent demo seed.

Re-running `seed-demo` is safe: every record is looked up by its natural key
and only created when missing. The applied version is stored in
`tenancy.tenant_setting` under `demo.seed_version`, so a future seed version can
add steps without duplicating anything.
"""
import calendar
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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
from app.models.platform import Plan, UsageMetric
from app.models.pms import AccommodationCategory, AccommodationUnit, Rate, RatePlan, RatePlanVersion
from app.models.tenancy import Subscription, Tenant, TenantSetting
from app.permissions import API_PERMISSIONS
from app.security.passwords import hash_password
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

SEED_VERSION = 1
VERSION_SETTING_KEY = "demo.seed_version"

_USAGE_METRICS = (
    ("reservation_confirmed", "reservation.confirmed"),
    ("restaurant_order_completed", "restaurant.order.completed"),
    ("laundry_job_completed", "laundry.job.completed"),
)


async def _first(session: AsyncSession, query):
    return (await session.execute(query)).scalars().first()


async def seed_demo(*, tenant_code: str, email: str, password: str) -> dict:
    now = datetime.now(timezone.utc)
    today = date.today()
    email = email.strip().lower()

    async with get_session_factory()() as session:
        tenant = await _first(session, select(Tenant).where(Tenant.code == tenant_code))
        created_tenant = False
        if tenant is None:
            tenant = Tenant(code=tenant_code, name="Demo Hospitality", region_code="eu-west", currency_code="EUR")
            session.add(tenant)
            await session.flush()
            created_tenant = True
        user = await _first(session, select(User).where(User.email == email))
        if user is None:
            user = User(email=email, display_name="Demo Admin")
            session.add(user)
            await session.flush()
            session.add(
                UserCredential(
                    user_id=user.id,
                    password_hash=hash_password(password),
                    password_changed_at=now,
                )
            )
        for code, event_type in _USAGE_METRICS:
            if await _first(session, select(UsageMetric.id).where(UsageMetric.event_type == event_type)) is None:
                session.add(UsageMetric(code=code, name=event_type, event_type=event_type, unit="event"))
        plan = await _first(session, select(Plan).where(Plan.code == "demo"))
        if plan is None:
            plan = Plan(code="demo", name="Demo Plan", billing_interval="monthly")
            session.add(plan)
            await session.flush()
        await session.commit()
        tenant_id, user_id, plan_id = tenant.id, user.id, plan.id

    async with tenant_session(tenant_id) as session:
        version_row = await _first(session, select(TenantSetting).where(TenantSetting.key == VERSION_SETTING_KEY))
        current_version = int((version_row.value or {}).get("version", 0)) if version_row else 0
        if current_version >= SEED_VERSION:
            return {
                "status": "already_seeded",
                "seed_version": current_version,
                "tenant_id": str(tenant_id),
                "tenant_code": tenant_code,
                "email": email,
            }

        membership = await _first(
            session,
            select(TenantMembership).where(
                TenantMembership.tenant_id == tenant_id, TenantMembership.user_id == user_id
            ),
        )
        if membership is None:
            membership = TenantMembership(
                tenant_id=tenant_id, user_id=user_id, status="active", joined_at=now, created_by=user_id
            )
            session.add(membership)
            await session.flush()

        role = await _first(session, select(Role).where(Role.tenant_id == tenant_id, Role.code == "owner"))
        if role is None:
            role = Role(tenant_id=tenant_id, code="owner", name="Owner", is_system=True, created_by=user_id)
            session.add(role)
            await session.flush()
        for code in API_PERMISSIONS:
            permission = await _first(session, select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(code=code, module_code=module_code_for(code))
                session.add(permission)
                await session.flush()
            link = await _first(
                session,
                select(RolePermission.id).where(
                    RolePermission.role_id == role.id, RolePermission.permission_id == permission.id
                ),
            )
            if link is None:
                session.add(
                    RolePermission(
                        tenant_id=tenant_id, role_id=role.id, permission_id=permission.id, created_by=user_id
                    )
                )
        member_role = await _first(
            session,
            select(TenantMembershipRole.id).where(
                TenantMembershipRole.membership_id == membership.id, TenantMembershipRole.role_id == role.id
            ),
        )
        if member_role is None:
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=now,
                )
            )

        subscription = await _first(session, select(Subscription).where(Subscription.tenant_id == tenant_id))
        if subscription is None:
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

        org = await _first(session, select(Organization).where(Organization.tenant_id == tenant_id, Organization.code == "DEMO"))
        if org is None:
            org = Organization(
                tenant_id=tenant_id, code="DEMO", name="Demo Group", organization_type="group", created_by=user_id
            )
            session.add(org)
            await session.flush()
        entity = await _first(
            session, select(LegalEntity).where(LegalEntity.tenant_id == tenant_id, LegalEntity.code == "DEMO-LE")
        )
        if entity is None:
            entity = LegalEntity(
                tenant_id=tenant_id, organization_id=org.id, code="DEMO-LE", legal_name="Demo Hospitality LLC", created_by=user_id
            )
            session.add(entity)
            await session.flush()
        prop = await _first(session, select(Property).where(Property.tenant_id == tenant_id, Property.code == "DEMO"))
        if prop is None:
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
        property_link = await _first(
            session,
            select(PropertyLegalEntity.id).where(
                PropertyLegalEntity.property_id == prop.id, PropertyLegalEntity.legal_entity_id == entity.id
            ),
        )
        if property_link is None:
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
        department = await _first(
            session, select(Department).where(Department.tenant_id == tenant_id, Department.code == "FO")
        )
        if department is None:
            session.add(
                Department(
                    tenant_id=tenant_id, property_id=prop.id, code="FO", name="Front Office", department_type="front_office"
                )
            )

        category = await _first(
            session,
            select(AccommodationCategory).where(
                AccommodationCategory.tenant_id == tenant_id, AccommodationCategory.code == "DLX"
            ),
        )
        if category is None:
            category = AccommodationCategory(
                tenant_id=tenant_id,
                property_id=prop.id,
                code="DLX",
                name="Deluxe Room",
                category_type="room",
                created_by=user_id,
            )
            session.add(category)
            await session.flush()
        unit = await _first(
            session,
            select(AccommodationUnit).where(
                AccommodationUnit.tenant_id == tenant_id, AccommodationUnit.code == "101"
            ),
        )
        if unit is None:
            unit = AccommodationUnit(
                tenant_id=tenant_id,
                property_id=prop.id,
                accommodation_category_id=category.id,
                code="101",
                created_by=user_id,
            )
            session.add(unit)
            await session.flush()

        book = await _first(
            session, select(AccountingBook).where(AccountingBook.tenant_id == tenant_id, AccountingBook.code == "MAIN")
        )
        if book is None:
            book = AccountingBook(
                tenant_id=tenant_id,
                legal_entity_id=entity.id,
                code="MAIN",
                name="Main Book",
                book_type="operational",
                created_by=user_id,
            )
            session.add(book)
            await session.flush()
        period = await _first(
            session,
            select(FinancialPeriod).where(
                FinancialPeriod.accounting_book_id == book.id,
                FinancialPeriod.year == today.year,
                FinancialPeriod.month == today.month,
            ),
        )
        if period is None:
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

        guest = await _first(
            session,
            select(GuestProfile).where(
                GuestProfile.tenant_id == tenant_id,
                GuestProfile.first_name == "Demo",
                GuestProfile.last_name == "Guest",
            ),
        )
        if guest is None:
            guest = GuestProfile(
                tenant_id=tenant_id, guest_type="individual", first_name="Demo", last_name="Guest", created_by=user_id
            )
            session.add(guest)
            await session.flush()

        rate_plan = await _first(
            session, select(RatePlan).where(RatePlan.tenant_id == tenant_id, RatePlan.code == "BAR")
        )
        if rate_plan is None:
            rate_plan = RatePlan(
                tenant_id=tenant_id, property_id=prop.id, code="BAR", name="Best Available", created_by=user_id
            )
            session.add(rate_plan)
            await session.flush()
        version = await _first(
            session,
            select(RatePlanVersion).where(
                RatePlanVersion.rate_plan_id == rate_plan.id, RatePlanVersion.version_no == 1
            ),
        )
        if version is None:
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
        rate = await _first(
            session,
            select(Rate.id).where(
                Rate.rate_plan_version_id == version.id,
                Rate.accommodation_category_id == category.id,
            ),
        )
        if rate is None:
            session.add(
                Rate(
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    rate_plan_version_id=version.id,
                    accommodation_category_id=category.id,
                    amount=Decimal("120.0000"),
                )
            )

        if version_row is None:
            session.add(TenantSetting(tenant_id=tenant_id, key=VERSION_SETTING_KEY, value={"version": SEED_VERSION}))
        else:
            version_row.value = {"version": SEED_VERSION}

        return {
            "status": "created" if created_tenant else "updated",
            "seed_version": SEED_VERSION,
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
