# Release checklist

Follow this for every deploy. Copy it into the release ticket and tick each line.

## 1. Before you tag

- [ ] `main` is green in CI (backend lint + tests + coverage gate, frontend
      lint + tests + build, docs validator, E2E).
- [ ] `./scripts/check-api-drift.sh` passes (OpenAPI + typed client current).
- [ ] `documentations/hospitality-erp-architecture` validator passes if docs changed.
- [ ] A fresh backup of the target database exists
      (`./scripts/backup-database.sh`) and is stored off-host.

## 2. Migrations

- [ ] Review the new `migrations/versions/*` files: no destructive change,
      indexes created concurrently where the table is large, `NOT VALID`
      foreign keys on RLS tables.
- [ ] On staging: `.venv/bin/alembic upgrade head`, then `.venv/bin/alembic current`
      shows the new head.
- [ ] Downgrade path is understood. Migrations are forward-only in
      production; restoring the pre-deploy backup is the rollback for data.

## 3. Environment changes

- [ ] Diff `.env.example` against the deployment's environment. New variables
      this release may include: `HOSPITALITY_RELEASE`, `HOSPITALITY_SENTRY_DSN`,
      `HOSPITALITY_CORS_ORIGINS`, `HOSPITALITY_POS_*`, `HOSPITALITY_CHECK_MIGRATIONS_ON_STARTUP`,
      `HOSPITALITY_DB_CONNECT_*`, `HOSPITALITY_RATE_LIMIT_*`,
      `HOSPITALITY_IDEMPOTENCY_*`, `HOSPITALITY_CIRCUIT_BREAKER_*`,
      `HOSPITALITY_MAX_REQUEST_BODY_BYTES`, `HOSPITALITY_SECRET_KEY_PREVIOUS`.
- [ ] Secrets rotated this release? Keep the old key in
      `HOSPITALITY_SECRET_KEY_PREVIOUS` until the access-token lifetime passed.

## 4. Deploy

- [ ] Build and push the image (multi-stage, runs as `app`, uid 1000).
- [ ] `docker compose up -d` (or the platform equivalent) with the new tag.
- [ ] API startup logs show: migrations checked, platform admin bootstrap
      status, no secret or PII.

## 5. Smoke test

- [ ] `curl /health` → 200; `curl /health/ready` → 200 with
      `"status": "ready"` and a sane `bootstrap` block.
- [ ] `curl /metrics` → `status` not `degraded` (or the alert is understood).
- [ ] Login as the platform admin (`admin-status` shows the admin and tenant).
- [ ] Open one tenant screen (reservations), one POS action (X report) and the
      Access screen.
- [ ] Worker: outbox dispatches (check `outbox.monitor` counts and the queue).

## 6. Rollback

- [ ] Application: redeploy the previous image tag.
- [ ] Database: stop writers, restore the pre-deploy backup into a new
      database, point `HOSPITALITY_DATABASE_URL` at it (see
      `docs/runbooks/backup-restore.md`).
- [ ] Never run `alembic downgrade` on production data without an explicit
      written decision.
- [ ] Record what happened and open a follow-up.

## 7. After the deploy

- [ ] Watch `/metrics` alerts, error logs and dead letters for 30 minutes.
- [ ] Confirm the release tag appears in logs (`release=...`).
- [ ] Update the README / changelog if user-facing behavior changed.

## Sign-off

| Release | Date | Deployed by | Smoke test | Rollback needed? |
|---|---|---|---|---|
| | | | | |
