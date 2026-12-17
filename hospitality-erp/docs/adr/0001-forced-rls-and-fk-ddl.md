# ADR 0001 - Forced RLS and foreign-key DDL

**Status:** Accepted

## Context
Every tenant-owned table uses `ENABLE` + `FORCE ROW LEVEL SECURITY`. `FORCE` makes the policy apply even to the table owner, which is the application role. Adding a foreign key via `ALTER TABLE` validates existing rows by scanning both the referencing and referenced tables - as the owner, and therefore under the policy. With no `app.tenant_id` set, the policy raises `unrecognized configuration parameter`.

## Decision
Migrations that add a foreign key between forced-RLS tables temporarily run `ALTER TABLE ... NO FORCE ROW LEVEL SECURITY` on both sides, add the constraint, and restore `FORCE` immediately in the same transaction. This is DDL-only and never exposes data to application queries.

## Consequences
- The constraint is validated against all rows, across tenants.
- The policy remains enabled throughout; only the owner-bypass is lifted for the statement.
- Any future cross-schema FK migration must follow the same pattern.
