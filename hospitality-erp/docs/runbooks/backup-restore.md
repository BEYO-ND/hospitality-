# Backup and restore runbook

Covers the PostgreSQL database that holds every tenant's data. Redis is not
backed up: it holds the Celery queue, rate-limit windows, idempotency replays
and circuit-breaker state. Losing it delays work but loses no business data
(the outbox and ledger in PostgreSQL are the source of truth).

## 1. What, where, how long

| Item | Value |
|---|---|
| Format | `pg_dump --format=custom` (compressed, restorable with `pg_restore`) |
| Location | `hospitality-erp/backups/` (`BACKUP_DIR`) or off-host storage |
| Name | `hospitality-YYYYmmddTHHMMSSZ.dump` + `.sha256` |
| Retention | 14 days (`BACKUP_RETENTION_DAYS`) |
| Schedule | `docker compose` service `backup`, every 24h (`BACKUP_INTERVAL_SECONDS`) |
| Credentials | `HOSPITALITY_DATABASE_URL` from `.env` or the environment |

`backups/` is gitignored: dumps contain real data and must never be committed.

### Required database role

Tenant tables use **forced row-level security**, so `pg_dump` must run as a
role that can bypass it (the managed admin role, or a dedicated role with
`BYPASSRLS` and read access). An ordinary application role fails with
`query would be affected by row-level security policy`. The `pg_dump`/`pg_restore`
major version must also be at least the server's (Supabase currently runs
PostgreSQL 17; the `backup` Compose service uses `postgres:17`).

## 2. Automated schedule

The Compose stack includes a `backup` service that runs `scripts/backup-loop.sh`:

```bash
cd hospitality-erp
mkdir -p backups
DOCKER_HOST=unix:///var/run/docker.sock docker compose up -d backup
docker compose logs -f backup      # one line per run
```

Alternative for servers without Compose - a cron entry:

```cron
# Daily at 02:30, keep the log
30 2 * * * cd /srv/hospitality-erp && ENV_FILE=/srv/hospitality-erp/.env BACKUP_DIR=/srv/backups ./scripts/backup-database.sh >> /var/log/hospitality-backup.log 2>&1
```

Production deployments should additionally rely on the database provider's
managed backups / point-in-time recovery (for Supabase: Project Settings →
Database → Backups) and copy dumps off-host.

## 3. Manual backup

```bash
cd hospitality-erp
./scripts/backup-database.sh
# or with explicit settings:
HOSPITALITY_DATABASE_URL='postgresql://user:pass@host:5432/db' BACKUP_DIR=/tmp/backups ./scripts/backup-database.sh
```

The script normalizes `postgresql+asyncpg://` URLs, writes the dump plus a
SHA-256 file, and prunes dumps older than the retention window.

## 4. Verify a backup

```bash
cd hospitality-erp
d=$(ls -t backups/*.dump | head -1)
sha256sum -c <(awk '{print $1"  '"$d"'"}' "$d.sha256")
pg_restore --list "$d" | head          # must list schemas/tables, not error
```

## 5. Restore procedure

Never restore over the live database. Restore into a fresh database, verify,
then switch the application over.

```bash
# 1. Create an empty target database (same owner/extension expectations).
createdb -h localhost -U hospitality hospitality_restore

# 2. Point the restore at it and confirm.
cd hospitality-erp
HOSPITALITY_DATABASE_URL='postgresql://hospitality:hospitality@localhost:5432/hospitality_restore' \
HOSPITALITY_ENVIRONMENT=local \
  ./scripts/restore-database.sh backups/hospitality-YYYYmmddTHHMMSSZ.dump --yes

# 3. Verify schema revision and row counts.
cd backend
HOSPITALITY_DATABASE_URL='postgresql+asyncpg://hospitality:hospitality@localhost:5432/hospitality_restore' \
  .venv/bin/alembic current          # must print the same head as `alembic heads`
psql -h localhost -U hospitality hospitality_restore -c 'SELECT count(*) FROM tenancy.tenant;'

# 4. Run the test suite against the restored copy before cutover.
HOSPITALITY_DATABASE_URL='postgresql+asyncpg://hospitality:hospitality@localhost:5432/hospitality_restore' \
  .venv/bin/pytest -q

# 5. Cut over: stop the API/worker, rename databases (or update .env), start again.
```

The script refuses to run without `--yes`, checks the SHA-256 when present, and
refuses a `production` target unless `--allow-production` is also passed.

## 6. Restore drill

Item 99 of `TODO.md`: perform a restore into a scratch database once per
quarter and record the measured recovery time here. A backup that was never
restored is not a backup.

| Date | Dump | Restore time | Verified by |
|---|---|---|---|
| 2026-12-23 | configured Supabase database, 1.7 MB, revision 0048 | backup 2m50s + restore 12s | restored into a disposable `postgres:17` container: `alembic_version = 0048_hot_path_indexes`, 3 tenants / 3 users / 1 platform admin, all 9 core schemas present |

Notes from the drill:

- The dump contains Supabase-managed roles (`anon`, `service_role`,
  `supabase_admin`, …) and the `supabase_vault` extension. A vanilla
  PostgreSQL target reports those as errors; they are unrelated to application
  data. A full restore should target a Supabase-compatible instance, or use
  the provider's own restore tooling.
- The application schemas and rows restore cleanly; `pg_restore` should run
  without `--single-transaction` when the target is not Supabase-compatible,
  so one infrastructure error does not roll back the data.

## 7. Troubleshooting

- `pg_dump: server version: 16.x; pg_dump version: 15.x` - install client tools
  matching (or newer than) the server major version.
- `password authentication failed` - export `PGPASSWORD` or put the password in
  the URL; check `.env` is readable from the working directory.
- `permission denied for schema ...` - restore as the database owner or grant
  the target role membership.
- Restore stops on an existing object - the target was not empty; create a new
  database instead of forcing `--clean` over live data.
