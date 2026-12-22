#!/usr/bin/env bash
# List foreign keys without a covering index (leading columns in FK order).
#
# Usage:
#   scripts/audit-fk-indexes.sh            # per-schema summary
#   scripts/audit-fk-indexes.sh --detail   # every uncovered FK
#
# A "covering" index has the FK columns as its leading columns in the same
# order. Partial/expression indexes are treated as covering only when their
# key columns match; predicate usefulness still needs a human review.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env}"
MODE="${1:-summary}"

read_env() {
  local key="$1"
  [[ -f "$ENV_FILE" ]] || return 0
  sed -n "s/^${key}=//p" "$ENV_FILE" | tail -n 1 | sed -e 's/^["'\'']//' -e 's/["'\'']$//'
}

DATABASE_URL="${HOSPITALITY_DATABASE_URL:-$(read_env HOSPITALITY_DATABASE_URL)}"
if [[ -z "$DATABASE_URL" ]]; then
  echo "error: HOSPITALITY_DATABASE_URL is not set (environment or $ENV_FILE)" >&2
  exit 1
fi
DATABASE_URL="${DATABASE_URL/postgresql+asyncpg:/postgresql:}"
DATABASE_URL="${DATABASE_URL%%\?*}"

AUDIT_SQL=$(cat <<'SQL'
WITH fk AS (
  SELECT conrelid AS relid, conname, conkey::int[] AS conkey FROM pg_constraint WHERE contype = 'f'
), idx AS (
  SELECT indrelid AS relid, indkey::int[] AS cols FROM pg_index WHERE indisvalid
), uncovered AS (
  SELECT n.nspname AS schema, c.relname AS table_name, fk.conname
  FROM fk
  JOIN pg_class c ON c.oid = fk.relid
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')
    AND NOT EXISTS (
      SELECT 1 FROM idx
      WHERE idx.relid = fk.relid
        -- indkey is 0-based; normalize before comparing with conkey.
        AND (SELECT array_agg(v ORDER BY o) FROM unnest(idx.cols) WITH ORDINALITY AS u(v, o)
             WHERE o <= cardinality(fk.conkey)) = fk.conkey
    )
)
SQL
)

if [[ "$MODE" == "--detail" ]]; then
  psql "$DATABASE_URL" -t -A -F ' | ' -c "$AUDIT_SQL SELECT schema, table_name, conname FROM uncovered ORDER BY 1, 2, 3;"
else
  psql "$DATABASE_URL" -t -A -F ' | ' -c "$AUDIT_SQL SELECT schema, count(*) FROM uncovered GROUP BY schema ORDER BY 2 DESC, 1;"
fi
