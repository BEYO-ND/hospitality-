# Development Guide

How to run, test and extend the Hospitality ERP implementation. All commands below were executed successfully in this workspace unless marked otherwise.

## 1. Layout

Architecture Decision Records live in `docs/adr/` (see its README for the index).

```
hospitality-erp/
  backend/          FastAPI + SQLAlchemy 2 + Alembic (Python 3.12)
  frontend/         React + TypeScript + Vite
  docker-compose.yml
documentations/hospitality-erp-architecture/   Architecture blueprint (source of truth)
```

## 2. Backend setup

```bash
cd hospitality-erp/backend
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
```

The default settings expect PostgreSQL at `localhost:5432` with role/database `hospitality` / `hospitality`. On this machine a local PostgreSQL 16 server is used; the Compose `postgres` service is mapped to host port `5433` so both can run (containers still use `postgres:5432`). The full Compose stack has been verified end to end. Redis runs from Compose:

```bash
cd hospitality-erp
DOCKER_HOST=unix:///var/run/docker.sock docker compose up -d redis
```

(Docker is reachable only through that socket path in this environment.)

## 3. Database migrations

```bash
cd hospitality-erp/backend
.venv/bin/alembic upgrade head
.venv/bin/alembic current        # 0037_audit_platform_scope (head)
.venv/bin/alembic downgrade base # drops every schema - destructive
```

Migrations `0001_tenancy` … `0037_audit_platform_scope` build all 18 logical schemas. Tenant-owned tables use forced RLS with the `tenant_isolation` policy; the backend sets the context with `set_config('app.tenant_id', ..., true)` in `app/tenant_context.py`.

Shortcuts (from `backend/`): `make install migrate test lint cov run worker`.

## 4. Tests

```bash
cd hospitality-erp/backend
.venv/bin/ruff check app tests migrations   # lint
.venv/bin/pytest -q                          # 66 passed
.venv/bin/pytest -q --cov=app --cov-report=term  # coverage (93%)
```

Tests need the migrated database. They create and clean up their own tenants, so no fixture data is required.

## 4b. Bootstrap a usable tenant

```bash
cd hospitality-erp/backend
.venv/bin/python -m app.cli seed-demo --tenant-code demo --email demo@example.com --password demo-password
```

Creates an admin user, an owner role with every API permission, a property with one unit, a rate plan, an accounting book/period and a trial subscription. Login then uses tenant code `demo`.

To bootstrap a platform administrator (the platform API itself requires one, so this is the only way in), set `HOSPITALITY_PLATFORM_ADMIN_EMAIL` / `HOSPITALITY_PLATFORM_ADMIN_PASSWORD` in `.env` and run:

```bash
cd hospitality-erp/backend
.venv/bin/python -m app.cli create-platform-admin
# or pass values explicitly:
.venv/bin/python -m app.cli create-platform-admin --email admin@example.com --password admin-password
```

The command is idempotent: it creates the user if the email does not exist yet, then grants (or reports) the platform admin record.

## 5. Run the API

```bash
cd hospitality-erp/backend
.venv/bin/uvicorn app.main:app --reload
# OpenAPI UI at http://localhost:8000/api/v1/docs
```

Login requires an existing tenant, membership, role and user credential (`POST /api/v1/auth/login` with email, password and tenant code).

## 6. Worker

```bash
cd hospitality-erp/backend
.venv/bin/celery -A app.worker.celery_app worker --loglevel=info
```

The worker dispatches a tenant's outbox and routes events to the billing and reporting consumers.

## 7. Frontend

```bash
cd hospitality-erp/frontend
npm install
npm run dev     # http://localhost:5173, proxies /api to :8000
npm test          # vitest (jsdom) - 74 tests
npm run lint      # eslint incl. jsx-a11y
npm run format:check
npm run build     # tsc -b && vite build
```

## 8. Documentation package

```bash
cd documentations/hospitality-erp-architecture
export PUPPETEER_EXECUTABLE_PATH=/usr/bin/google-chrome
python3 scripts/render-diagrams/render_all.py            # optional full re-render (~20 min)
python3 scripts/render-diagrams/export_pdfs.py            # optional
python3 scripts/validate-documentation.py                 # required check
```

## 8b. Encryption and hashing

Methods are pluggable and self-describing (`app/security/`): stored ciphertext and password hashes name the method that produced them, so a new method never breaks old data. Register the owner's method at startup and select it with `HOSPITALITY_ENCRYPTION_METHOD` / `HOSPITALITY_PASSWORD_HASH_METHOD`. An optional decrypt observer can feed a method-usage model. See ADR 0007.

## 9. Conventions

- Tenant context is always server-derived; never take `tenant_id` from the request body.
- Tenant-owned tables carry `tenant_id`, forced RLS and composite tenant-aware FKs.
- Cross-module effects go through approved interfaces and the transactional outbox, never by writing another module's tables.
- Finance alone posts journals and executes payments.
- Posted journals, stock movements and the audit log are immutable by database trigger.
- Every change is committed and pushed (decision R-24): `git add -A && git commit -m "..." && git push origin main`.
- Before pushing: backend suite green, frontend build green, documentation validator green.
