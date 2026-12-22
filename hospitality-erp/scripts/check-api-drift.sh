#!/usr/bin/env bash
# Fail when docs/openapi.json or the typed frontend client is stale.
# Used locally and by CI (no writes to the working tree).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$ROOT_DIR/backend"
FRONTEND="$ROOT_DIR/frontend"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

echo "Regenerating the OpenAPI spec..."
(cd "$BACKEND" && .venv/bin/python -m app.cli export-openapi --output "$work/openapi.json" >/dev/null)
if ! diff -u "$ROOT_DIR/docs/openapi.json" "$work/openapi.json"; then
  echo "error: docs/openapi.json is stale. Run: (cd backend && .venv/bin/python -m app.cli export-openapi)" >&2
  exit 1
fi

echo "Regenerating the typed client..."
(cd "$FRONTEND" && npx openapi-typescript "$work/openapi.json" -o "$work/schema.d.ts" >/dev/null)
if ! diff -u "$FRONTEND/src/api/schema.d.ts" "$work/schema.d.ts"; then
  echo "error: frontend/src/api/schema.d.ts is stale. Run: (cd frontend && npm run generate:api)" >&2
  exit 1
fi

echo "OpenAPI spec and typed client are up to date."
