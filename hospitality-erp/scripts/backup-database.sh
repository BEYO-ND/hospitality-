#!/usr/bin/env bash
# Dump the configured PostgreSQL database and prune old dumps.
#
# Configuration (environment or hospitality-erp/.env):
#   HOSPITALITY_DATABASE_URL   target database (required)
#   BACKUP_DIR                 where dumps are written (default: hospitality-erp/backups)
#   BACKUP_RETENTION_DAYS      dumps older than this are deleted (default: 14)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=_env.sh
source "$(dirname "${BASH_SOURCE[0]}")/_env.sh"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env}"
BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"

DATABASE_URL="${HOSPITALITY_DATABASE_URL:-$(read_env HOSPITALITY_DATABASE_URL)}"
if [[ -z "$DATABASE_URL" ]]; then
  echo "error: HOSPITALITY_DATABASE_URL is not set (environment or $ENV_FILE)" >&2
  exit 1
fi

# libpq tools cannot parse the SQLAlchemy/asyncpg URL format.
DATABASE_URL="$(normalize_database_url "$DATABASE_URL")"

if ! command -v pg_dump >/dev/null 2>&1; then
  echo "error: pg_dump not found (install the PostgreSQL client tools)" >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
target="$BACKUP_DIR/hospitality-$timestamp.dump"

echo "Backing up to $target"
# Custom format: compressed, restorable with pg_restore, supports --list.
if ! pg_dump --dbname="$DATABASE_URL" --format=custom --no-owner --file="$target"; then
  echo "hint: the backup role needs BYPASSRLS (tenant tables use forced RLS) and pg_dump must match the server major version" >&2
  rm -f "$target"
  exit 1
fi
sha256sum "$target" > "$target.sha256"

echo "Pruning dumps older than ${RETENTION_DAYS} days"
find "$BACKUP_DIR" -maxdepth 1 -name 'hospitality-*.dump' -mtime "+${RETENTION_DAYS}" -delete
find "$BACKUP_DIR" -maxdepth 1 -name 'hospitality-*.dump.sha256' -mtime "+${RETENTION_DAYS}" -delete

echo "Backup complete: $(du -h "$target" | cut -f1)"
