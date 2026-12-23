# Deployment guide

## First run

1. Provide a database and apply every migration. The API refuses to start when
   the schema is behind:

   ```bash
   cd hospitality-erp/backend
   .venv/bin/alembic upgrade head
   ```

2. Configure the deployment in `hospitality-erp/.env` (or real environment
   variables). The platform-admin bootstrap uses:

   ```dotenv
   HOSPITALITY_PLATFORM_ADMIN_EMAIL=admin@your-hotel.com
   HOSPITALITY_PLATFORM_ADMIN_PASSWORD=<strong password>
   HOSPITALITY_PLATFORM_ADMIN_DISPLAY_NAME=Platform Admin
   HOSPITALITY_PLATFORM_ADMIN_TENANT_CODE=your-tenant
   ```

3. Start the API. On startup it:

   - validates the settings and refuses to boot on invalid values,
   - waits for the database (retry + backoff),
   - verifies `alembic current == head`,
   - creates the tenant when it does not exist, then the user, an active
     membership and the platform admin, when the configured admin is missing.

   Existing users keep their password and existing admins keep their status -
   the bootstrap never overwrites anything. It is safe on every restart.

4. Check the result:

   ```bash
   curl -s localhost:8000/health/ready | jq .bootstrap
   cd hospitality-erp/backend && .venv/bin/python -m app.cli admin-status
   ```

## Vercel frontend

The Vite frontend is configured for a Vercel static deployment. Import the
repository into Vercel and set the project root directory to
`hospitality-erp/frontend`; `vercel.json` supplies the build command and output
directory.

Deploy the FastAPI backend separately on a persistent Python/container host
with PostgreSQL and Redis. The worker must also run there for background jobs;
Vercel hosts only the frontend in this setup. Set `VITE_API_BASE_URL` in the
Vercel project to the backend's public origin (for example,
`https://api.example.com`, without `/api/v1`). Configure
`HOSPITALITY_CORS_ORIGINS` on the backend to include the exact production
frontend origin (for example, `https://hospitality.example.com`).

Before exposing the deployment, configure the backend's production secrets and
bootstrap credentials, apply database migrations, and verify `/health/ready`.
Do not use the development values from `.env.example` in production.

## Behavior and safeguards

| Situation | Behavior |
|---|---|
| No admin credentials configured | Bootstrap is skipped |
| A platform admin already exists | Bootstrap is skipped |
| Tenant code does not exist | Tenant is created (region `eu-west`, currency `EUR`) |
| Tenant exists | Membership is created or reactivated |
| Two instances start together | The loser of the race logs and continues |
| `admin@example.com` / `change-me` outside `local` | Refused, never created |
| Bootstrap fails (permissions, database) | API keeps running; the error is logged and exposed in `/health/ready` → `bootstrap.last_error` |

Credentials are never logged or returned by any endpoint.

## CLI equivalents

```bash
cd hospitality-erp/backend
.venv/bin/python -m app.cli create-platform-admin   # same service as startup
.venv/bin/python -m app.cli admin-status            # JSON: admins + memberships
```

## Operations

- Backups and restores: `docs/runbooks/backup-restore.md`.
- Health: `/health` (liveness), `/health/ready` (database, Redis, bootstrap),
  `/metrics` (pool, queue, disk, worker heartbeat and threshold alerts).
- The worker must run for outbox dispatch, billing/reporting consumers and
  heartbeat-based monitoring: `celery -A app.worker.celery_app worker --loglevel=info`.
