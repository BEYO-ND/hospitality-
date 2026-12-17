# Hospitality ERP

Implementation workspace for the independent Hospitality Management ERP.

The architecture blueprint lives in `../documentations/hospitality-erp-architecture/` and is the source of truth for:
requirements and decisions, logical database models, API conventions, security rules and the 14-phase development roadmap.

Setup, migrations, tests and conventions: see `DEVELOPMENT.md`.

## Layout

```
docker-compose.yml      Local PostgreSQL and Redis
backend/                FastAPI / SQLAlchemy 2 backend skeleton
frontend/               Frontend (added later in Phase 1)
```

## Status

Phase 1 (foundation and tooling) in progress: backend dependencies installed, health test passing,
PostgreSQL and Redis available. No business module is implemented. See `backend/README.md`.
