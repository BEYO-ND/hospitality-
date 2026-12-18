# Hospitality ERP

Implementation workspace for the independent Hospitality Management ERP.

The architecture blueprint lives in `../documentations/hospitality-erp-architecture/` and is the source of truth for
requirements and decisions, logical database models, API conventions, security rules and the development roadmap.
Setup and conventions: `DEVELOPMENT.md`. Architecture Decision Records: `docs/adr/`.

## Layout

```
docker-compose.yml      PostgreSQL, Redis, API and worker services
backend/                FastAPI + SQLAlchemy 2 + Alembic (39 migrations)
frontend/               React + TypeScript + Vite client
docs/adr/               Architecture Decision Records
DEVELOPMENT.md          Setup, tests and conventions
```

CI runs from the repository root (`.github/workflows/ci.yml`): backend lint, migrations and tests, frontend tests
and build, and the documentation package validator.

## Status

- Database: all 18 logical schemas of the blueprint (198 tables), forced RLS on every tenant-owned table.
- Backend: permission-guarded APIs for tenancy, identity/RBAC, organization/property, platform and SaaS billing,
  PMS, guests/folios, restaurant, inventory, procurement, laundry, Finance, HR, housekeeping/maintenance,
  reporting, integrations and audit; transactional outbox, dispatcher and consumers.
- Frontend: login plus pages for reservations, folios, restaurant, inventory, procurement, HR payroll, billing,
  housekeeping, laundry, Finance, platform administration, reports and permissions.
- Tests: 66 backend tests (93% coverage, Ruff clean) and 98 frontend tests; production builds verified.

Open blueprint decision: R-23 (module-code taxonomy), recorded in ADR 0006.
