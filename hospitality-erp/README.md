# Hospitality ERP

Implementation workspace for the independent Hospitality Management ERP.

The architecture blueprint lives in `../documentations/hospitality-erp-architecture/` and is the source of truth for
requirements and decisions, logical database models, API conventions, security rules and the development roadmap.
Setup and conventions: `DEVELOPMENT.md`. Architecture Decision Records: `docs/adr/`.

## What it does

Multi-tenant hospitality management: front desk/PMS, restaurant and Point of Sale,
housekeeping and operations, inventory and procurement, laundry, HR and payroll,
finance, SaaS billing, notifications, integrations, reporting, audit and
platform administration.

## Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 async, Alembic, Pydantic |
| Database | PostgreSQL 16+, forced row-level security per tenant |
| Background | Celery worker + beat, Redis broker |
| Frontend | React 18, TypeScript, Vite, Tailwind, TanStack Query, Zustand |
| Auth | JWT access tokens + rotating opaque refresh tokens, tenant memberships |
| Tests | pytest (backend), Vitest + Testing Library (frontend), Playwright (E2E) |

## Architecture

### Request lifecycle

```
Browser ──► Vite/static host ──► FastAPI middleware stack
                                   security headers
                                   request/correlation id
                                   body-size limit
                                   CORS (only if configured)
                                 ──► route dependencies
                                   tenant context (JWT claims, or local headers only in `local`)
                                   permission check (deny by default)
                                 ──► service layer (business rules, audit, outbox)
                                 ──► async SQLAlchemy session
                                   SET LOCAL app.tenant_id
                                 ──► PostgreSQL (RLS enforces the tenant)
```

Errors always leave as one envelope: `{code, message, hint, request_id}` (plus `errors` for validation), with the same
id in the `X-Request-ID` header. Unhandled exceptions are logged with a traceback but never leak their text.

### Multi-tenancy

- `tenancy.tenant` is the boundary; users are global identities and join tenants through
  `identity.tenant_membership`.
- Every tenant-owned table carries `tenant_id`, **forced** RLS and the `tenant_isolation` policy keyed on
  `app.tenant_id`; a session without context fails closed.
- Tenant-aware composite foreign keys (`tenant_id, id`) make cross-tenant references impossible at the database level.
- Platform administration is a separate global scope (`platform.platform_admin`), never a tenant role.
- The test suite audits all tenant-owned tables for forced RLS + policy.

### Authentication and sessions

- Login is per tenant code: password verified against a self-describing hash (`scrypt` by default, pluggable).
- Short-lived HS256 access JWT (tenant, membership, session) + opaque refresh token stored only as SHA-256.
- Refresh rotation with reuse detection: replaying a consumed token revokes the whole login family.
- Sessions are revoked on password change, role removal, membership deactivation, tenant switch or logout.
- Lockout after repeated failures; failures and denials are audited.
- Shared POS tablets pair to a terminal with a short-lived pairing token and open short cashier sessions.

### RBAC

- `identity.permission` (catalog) → `identity.role` (per tenant) → `identity.role_permission` →
  `identity.tenant_membership_role` → membership.
- Standard role templates for POS (cashier/supervisor/manager); the tenant `administrator` role holds the full
  catalog.
- Guards: you cannot assign a role or grant a permission you do not hold yourself; a manager with a department only
  manages that department; refunds need a different approver.

### Background processing

- Transactional **outbox**: business transactions write `integrations.outbox_event` in the same commit.
- Celery dispatcher publishes due events (`SKIP LOCKED`), backs off and dead-letters after the retry limit; the worker
  routes events to billing and reporting consumers.
- Outbox/dead-letter retry endpoints, monitors, worker heartbeats and system metrics run on a beat schedule.

### Database domains (20 application schemas, 213 tables, 49 migrations)

| Schema | Domain |
|---|---|
| `tenancy` | tenants, settings, subscriptions |
| `identity` | users, credentials, sessions, memberships, roles, permissions, invitations |
| `platform` | modules, plans, platform admins/settings, usage metrics |
| `organization` / `property` | organizations, legal entities, properties, departments |
| `pms` | room inventory, rates, reservations, availability |
| `guests` | guest profiles, folios, lines, payments, deposits, refunds |
| `restaurant` | outlets, menus, recipes, orders, kitchen, payments |
| `pos` | terminals, shifts, cash movements, sales, lines, split payments, refunds, receipts, held sales |
| `inventory` | items, UoM, warehouses, stock ledger and balances |
| `procurement` | suppliers, requests, approvals, orders, receipts, invoices |
| `laundry` | linen types, batches, providers, jobs, condition logs |
| `hr` / `payroll` | employees, contracts, leave, attendance, payroll runs |
| `finance` | books, periods, accounts, journals, AP/AR, payments, assets, budgets, tax |
| `billing` | SaaS billing periods, usage, invoices, payments |
| `operations` | housekeeping, room status, maintenance assets/requests/work orders |
| `notifications` / `integrations` | templates, deliveries, webhooks, outbox, logs |
| `reporting` | projection read models (occupancy, revenue, stock) |
| `audit` | append-only platform audit log |

### Point of Sale

Terminal → shift (float, cash movements, expected vs counted) → sale → lines → split payments → receipt.
Discounts, voids and refunds are audited and approval-gated; X/Z reports summarise sales, tax, payment mix and cash
variance; held sales resume from any terminal; sold menu items issue stock through the inventory ledger (reversed on
full refund) and room charges post to the guest folio. The screen supports scan/search, keyboard checkout, tips and
service charge, offline queuing with idempotent replay, and thermal-style receipt reprints from sale history.

### Frontend

- One React shell: hash routing, session store (sessionStorage), theme store, permission-filtered navigation and
  breadcrumbs.
- TanStack Query with a global mutation-error toast; per-user table preferences in localStorage namespaced by
  membership.
- Shared design system: DataTable, Modal, Drawer, Toast, Field, Button, StatusBadge, skeletons, empty/error states,
  print sections.
- Pages: Home dashboard, Reservations, Folio, Housekeeping, Restaurant, POS, Inventory, Procurement, Laundry,
  Finance, Billing, HR, Access, Notifications, Platform administration, Reports, Permissions, Login.

### Observability and fail-safes

- Structured JSON logs with `request_id`, `correlation_id` and `release`; optional Sentry with PII scrubbing.
- `/health` (liveness), `/health/ready` (database, Redis, bootstrap status), `/metrics` (DB pool, Celery queue, disk,
  worker heartbeat, threshold alerts).
- Rate limiting on public auth endpoints, request-size caps, idempotency keys on money/stock writes, circuit
  breakers and hard timeouts for outbound calls, connect retry with backoff, optimistic locking on core records.
- Startup refuses to serve on invalid settings, unregistered crypto methods or stale migrations; when the database is
  unreachable it keeps retrying in the background rather than serving blind.

### Security

- Every route is authorized (an automated test fails on an unguarded route).
- Browser security headers, SSRF-guarded outbound URLs, no CORS by default, secrets never logged.
- Details and accepted risks: [`docs/security-review.md`](docs/security-review.md).

## Layout

```
docker-compose.yml      PostgreSQL, Redis, API, worker, frontend and backup services
backend/                FastAPI + SQLAlchemy 2 + Alembic (49 migrations), tests
frontend/               React + TypeScript + Vite client, unit and E2E tests
docs/                   deployment, security review, POS guide, runbooks, OpenAPI
docs/adr/               Architecture Decision Records
scripts/                backup/restore, API drift, FK index and N+1 audits
DEVELOPMENT.md          Setup, tests and conventions
TODO.md                 The 100-item roadmap (all items delivered)
```

## Quick start

```bash
cd hospitality-erp
cp .env.example .env            # set DATABASE_URL, SECRET_KEY, PLATFORM_ADMIN_*

# 1. Database schema (required before the API starts)
cd backend && .venv/bin/alembic upgrade head

# 2. API (validates .env, waits for the database, checks migrations,
#    creates the platform admin + tenant on first run)
.venv/bin/uvicorn app.main:app --reload

# 3. Worker
.venv/bin/celery -A app.worker.celery_app worker --loglevel=info

# 4. Frontend
cd ../frontend && npm install && npm run dev
```

Docker alternative: `docker compose up -d` from `hospitality-erp/`.

Useful CLI commands (from `backend/`):

```bash
.venv/bin/python -m app.cli admin-status           # who can sign in as platform admin
.venv/bin/python -m app.cli create-platform-admin  # idempotent bootstrap from .env
.venv/bin/python -m app.cli seed-demo              # versioned demo tenant
```

## Status

- Database: 20 application schemas, 213 tables, forced RLS on every tenant-owned table.
- Backend: full module coverage (see the schema table) with transactional outbox and consumers.
- Frontend: the pages listed above, light/dark themes, mobile card tables.
- Tests: 220 backend tests (93% coverage, Ruff clean), 248 frontend tests, 3 Playwright E2E flows,
  documentation-package validator.
- Open blueprint decision: R-23 (module-code taxonomy), recorded in ADR 0006.

## Testing

```bash
cd backend
.venv/bin/ruff check app tests migrations
.venv/bin/pytest -q                       # needs the migrated local PostgreSQL

cd ../frontend
npm run lint && npm run format:check
npm test                                 # Vitest
npm run test:e2e                         # Playwright flows
npm run build
```

CI (`.github/workflows/ci.yml`) runs all of the above plus the documentation
validator, coverage gates, dependency audits and OpenAPI/typed-client drift
checks.

## Documentation

- [`DEVELOPMENT.md`](DEVELOPMENT.md) - how to run, test and extend.
- [`docs/deployment.md`](docs/deployment.md) - first run, bootstrap, operations.
- [`docs/security-review.md`](docs/security-review.md) - OWASP-style review.
- [`docs/pos/operator-guide.md`](docs/pos/operator-guide.md) - POS and shift closing.
- [`docs/runbooks/`](docs/runbooks) - release checklist, backup/restore (with a
  measured drill), index and N+1 audits.
- [`docs/openapi.json`](docs/openapi.json) - the API contract.
- [`TODO.md`](TODO.md) - the roadmap and its status.
