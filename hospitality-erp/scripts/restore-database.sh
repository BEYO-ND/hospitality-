#!/usr/bin/env bash
# Restore a custom-format dump into the configured database.
#
# Usage: scripts/restore-database.sh <dump-file> --yes [--allow-production]
#
# Configuration (environment or hospitality-erp/.env):
#   HOSPITALITY_DATABASE_URL   target database (required)
#   HOSPITALITY_ENVIRONMENT    "production" requires --allow-production
#
# The target should be an empty database: this script does not drop objects.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=_env.sh
source "$(dirname "${BASH_SOURCE[0]}")/_env.sh"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env}"

dump="${1:-}"
shift || true
confirmed=no
allow_production=no
for arg in "$@"; do
  case "$arg" in
    --yes) confirmed=yes ;;
    --allow-production) allow_production=yes ;;
    *) echo "error: unknown option $arg" >&2; exit 2 ;;
  esac
done

if [[ -z "$dump" || ! -f "$dump" ]]; then
  echo "usage: $0 <dump-file> --yes [--allow-production]" >&2
  exit 2
fi
if [[ "$confirmed" != yes ]]; then
  echo "error: pass --yes to confirm this restore (it writes to the target database)" >&2
  exit 2
fi

DATABASE_URL="${HOSPITALITY_DATABASE_URL:-$(read_env HOSPITALITY_DATABASE_URL)}"
if [[ -z "$DATABASE_URL" ]]; then
  echo "error: HOSPITALITY_DATABASE_URL is not set (environment or $ENV_FILE)" >&2
  exit 1
fi
DATABASE_URL="$(normalize_database_url "$DATABASE_URL")"

environment="${HOSPITALITY_ENVIRONMENT:-$(read_env HOSPITALITY_ENVIRONMENT)}"
if [[ "$environment" == "production" && "$allow_production" != yes ]]; then
  echo "error: refusing to restore into production without --allow-production" >&2
  exit 1
fi

if [[ -f "$dump.sha256" ]]; then
  expected="$(cut -d' ' -f1 "$dump.sha256")"
  actual="$(sha256sum "$dump" | cut -d' ' -f1)"
  if [[ "$expected" != "$actual" ]]; then
    echo "error: checksum mismatch for $dump" >&2
    exit 1
  fi
  echo "Checksum OK"
fi

echo "Restoring $dump into the configured database (${environment:-unknown} environment)"
pg_restore --dbname="$DATABASE_URL" --no-owner --exit-on-error --single-transaction "$dump"
echo "Restore complete. Verify with: cd backend && .venv/bin/alembic current && .venv/bin/pytest -q"
