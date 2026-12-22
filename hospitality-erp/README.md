# Hospitality ERP

Implementation workspace for the independent Hospitality Management ERP.

The architecture blueprint lives in `../documentations/hospitality-erp-architecture/` and is the source of truth for
requirements and decisions, logical database models, API conventions, security rules and the development roadmap.
Setup and conventions: `DEVELOPMENT.md`. Architecture Decision Records: `docs/adr/`.

## Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 async, Alembic, Pydantic |
| Database | PostgreSQL 16+, forced row-level security per tenant |
| Background | Celery worker + beat, Redis broker |
| Frontend | React 18, TypeScript, Vite, Tailwind, TanStack Query, Zustand |
| Auth | JWT access tokens + rotating opaque refresh tokens, tenant memberships |
| Tests | pytest (backend), Vitest + Testing Library (frontend), Playwright (E2E) |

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

- Database: all 18 logical schemas of the blueprint, forced RLS on every tenant-owned table.
- Backend: permission-guarded APIs for tenancy, identity/RBAC, organization/property, platform and SaaS billing,
  PMS, guests/folios, restaurant, inventory, procurement, laundry, Finance, HR, housekeeping/maintenance,
  reporting, integrations, audit and Point of Sale (terminals, shifts, split payments, refunds, X/Z reports,
  offline replay); transactional outbox, dispatcher and consumers.
- Frontend: login plus pages for reservations, folios, restaurant, POS, inventory, procurement, HR payroll,
  billing, housekeeping, laundry, Finance, platform administration, reports, access management and permissions.
- Tests: 220 backend tests (93% coverage, Ruff clean), 241 frontend tests, 3 Playwright E2E flows.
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
validator, coverage gates and OpenAPI/typed-client drift checks.

## Security model

- Every tenant-owned table has forced RLS keyed by `app.tenant_id`; API handlers
  never trust tenant ids from the request.
- Every route is authorized (an automated test fails on an unguarded route).
- Platform administration is separate from tenant roles.
- Sessions are revoked on password change, role removal or membership
  deactivation; refresh-token reuse revokes the family.
- Details: [`docs/security-review.md`](docs/security-review.md).

## Documentation

- [`DEVELOPMENT.md`](DEVELOPMENT.md) - how to run, test and extend.
- [`docs/deployment.md`](docs/deployment.md) - first run, bootstrap, operations.
- [`docs/security-review.md`](docs/security-review.md) - OWASP-style review.
- [`docs/pos/operator-guide.md`](docs/pos/operator-guide.md) - POS and shift closing.
- [`docs/runbooks/`](docs/runbooks) - release checklist, backup/restore (with a
  measured drill), index and N+1 audits.
- [`docs/openapi.json`](docs/openapi.json) - the API contract.
- [`TODO.md`](TODO.md) - the roadmap and its status.
