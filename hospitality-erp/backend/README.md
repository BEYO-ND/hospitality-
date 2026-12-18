# Backend

FastAPI + SQLAlchemy 2 skeleton for the Hospitality Management ERP.

## Status

Phase 1 only: application factory, settings and a `/health` endpoint. No business tables or modules exist yet.
Tenant isolation (RLS) and identity are Phase 2 and 3 of the roadmap.

## Layout

```
app/
  main.py       FastAPI application factory and health endpoint
  settings.py   Environment-driven settings (pydantic-settings)
  db.py         Async SQLAlchemy engine and session factory
  models/       SQLAlchemy models (tenancy incl. subscriptions; identity; organization/property; platform catalog; SaaS billing; PMS inventory/rates and reservations; guests/folios; restaurant menus)
  tenant_context.py  Transaction-local RLS context (set_config app.tenant_id)
  dependencies.py    Request tenant resolution and tenant-scoped session dependency
  services/
    tenancy.py       Platform-level tenant create/read/update (no RLS context)
    authorization.py Effective permission resolution for a membership
    auth.py          Password hashing/verification, lockout, session issue/revoke (R-11)
    tokens.py        Short-lived access-token creation/verification (JWT HS256)
    invitations.py   Tenant invitation create/accept
    access_admin.py  Role creation, membership listing and role assignment
    billing.py       Billable event capture and monthly usage aggregation
    reporting.py     Idempotent read-model projections from outbox events
  security/
    encryption.py    Pluggable encryption registry with versioned envelopes
    passwords.py     Pluggable password-hashing registry (scrypt default)
  schemas/
    auth.py          Login, refresh and invitation-acceptance models
    access.py        Settings, role, membership-role and invitation models
    organization.py  Organization, legal entity, property, department, mapping models
    pms.py           Reservation create/action models
  api/
    organization.py  Organization/property/department/mapping endpoints
    reporting.py     Read-only occupancy, revenue and stock report endpoints
    pms.py           Reservation list/create/confirm/check-in/check-out/cancel endpoints
migrations/     Alembic environment and versions (0001_tenancy ... 0036_usage_metric_unique)
tests/
  test_health.py
  test_tenant_isolation.py  Integration test: per-tenant visibility, blocked cross-tenant writes, fail-closed without context
  test_tenant_dependency.py API test: 401 without context, per-tenant settings per request
  test_tenancy_service.py   Tenant service CRUD and duplicate-code handling
  test_identity_baseline.py Identity constraints: case-insensitive email, one credential per user
  test_identity_access.py   Membership/role/permission isolation and composite-FK rejection
  test_authorization.py     Permission enforcement: 401 without context, 403 without grant, 200 with grant
  test_auth_service.py      Password hashing, lockout and session lifecycle (R-11)
  test_login_api.py         Login by tenant code, bearer authentication, refresh rotation, expiry, logout
  test_invitations.py       Invitation acceptance: membership activation, initial role, email match, expiry
  test_access_admin.py      Settings, role creation, permission/membership listing, role assignment, invitations
  test_invitation_accept_api.py Public acceptance: membership activation, initial role, wrong password, repeat use
  test_organization_property.py RLS plus composite FKs for organization, legal entity, property and department
  test_organization_api.py  Organization, legal entity, property, department and mapping endpoints
  test_platform_catalog.py  Platform catalog unique constraints
  test_subscription.py      Subscription RLS, one active subscription, cross-tenant property fee rejected
  test_billing.py           SaaS billing: period uniqueness, usage idempotency, summary totals, RLS, no hotel-ledger FKs
  test_pms_inventory.py     PMS inventory/pricing: unit, season and rate-scope uniqueness, RLS
  test_pms_reservation.py   R-13 overlap exclusion, tentative holds, lookup transitions, nightly-rate uniqueness
  test_guests_folios.py     Reservation-to-guest FK, folio idempotency, one captured payment per deposit, allocation
  test_restaurant_menus.py  Outlet/menu/section/item/price constraints, price-scope uniqueness, RLS
  test_restaurant_orders.py Order line idempotency, kitchen prepared-quantity check, payment, RLS
  test_meal_packages.py    R-20 revision uniqueness, package item uniqueness, recipe version and menu link
  test_inventory_master.py UoM conversion, item-code scope, cross-tenant location, RLS
  test_inventory_ledger.py Movement idempotency, balance-effect check, balance uniqueness, counts, RLS
  test_procurement_foundation.py Primary contact uniqueness, approval target check, batch supplier FK, RLS
  test_procurement_orders.py PO number uniqueness, approval step uniqueness, received-quantity cap, RLS
  test_laundry_master.py   Provider price uniqueness, condition lookup and transitions, batch quantity, RLS
  test_worker_dispatch.py  End-to-end outbox dispatch through the worker consumers (usage + reporting)
  test_reservation_concurrency.py Concurrent overlapping reservations: exactly one commits (GiST exclusion)
  test_outbox_concurrency.py Two dispatchers publish each event exactly once (SKIP LOCKED)
  test_tenant_isolation_audit.py Catalog audit: all 185 tenant-owned tables have forced RLS and a policy
  test_service_branches.py Restaurant and subscription service branch coverage (invalid states, toggles, guards)
  test_hr_service_branches.py Leave and expense workflow branches (balance guards, decisions, states)
  test_finance_foundation.py Book/period/account/tax constraints, resolved tax-code FKs, RLS
  test_finance_journals.py Balanced posting, unbalanced rejection, posted immutability, status marker
  test_finance_ap_ar.py     Allocation target check, reconciliation difference check, RLS
  test_finance_tail.py     Budget/asset-depreciation/elimination uniqueness, intercompany entity check, RLS
  test_hr_foundation.py    One active contract and primary assignment, attendance uniqueness, RLS
  test_hr_leave_payroll.py Leave balance formula, payroll detail uniqueness, expense line uniqueness, RLS
  test_operations_foundation.py Room-status log change check, task dedupe, inspection item uniqueness, RLS
  test_pms_api.py           Reservation lifecycle API: tentative hold, confirm, overlap 409, check-in/out, outbox events
  test_billing_consumer.py  Idempotent usage capture, rate resolution and monthly aggregation
  test_outbox_dispatcher.py Success, retry backoff, not-due skip and dead-lettering
  test_reporting.py         Idempotent occupancy, revenue and stock projections plus report API
  test_integrations.py     Outbox constraints, webhook delivery uniqueness, SaaS usage-to-outbox FK, RLS
pyproject.toml
alembic.ini
```

## Migrations

```bash
cd hospitality-erp/backend
.venv/bin/alembic upgrade head
.venv/bin/alembic downgrade base
```

`0001_tenancy` creates `tenancy.tenant` and `tenancy.tenant_setting`, the `updated_at` trigger, and forced RLS
with the `tenant_isolation` policy on `tenant_setting` (DB-00 section 4). The policy reads
`current_setting('app.tenant_id')`, so a session without tenant context fails closed.


## Run (once dependencies are installed)

```bash
cd hospitality-erp
docker compose up -d postgres redis
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
uvicorn app.main:app --reload
pytest
```

## Environment notes (this machine, verified)

- Docker is reachable only through `DOCKER_HOST=unix:///var/run/docker.sock` here; the default Docker Desktop socket path does not exist.
- A local PostgreSQL 16 server listens on `5432`; the Compose `postgres` service is therefore mapped to host port `5433` (containers still use `postgres:5432` internally). The live development database is the local server with role/database `hospitality` (created 2026-12-17), reachable by asyncpg.
- Redis runs from Compose (`hospitality-redis`, `redis-cli ping` → `PONG`).


Dependencies are not installed in the documentation workspace, so only syntax checks have been run here.
