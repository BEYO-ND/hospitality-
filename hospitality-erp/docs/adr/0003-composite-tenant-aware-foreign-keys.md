# ADR 0003 - Composite tenant-aware foreign keys

**Status:** Accepted

## Context
A plain FK on `parent_id` lets a row in tenant A reference a row in tenant B if a query is defective or RLS is bypassed.

## Decision
Parents expose `UNIQUE (tenant_id, id)` (and often `UNIQUE (tenant_id, <scope>, id)`), and children reference `(tenant_id, parent_id)`. The `tenant_id` column is shared by the FK and the RLS policy, so a cross-tenant reference is impossible at the database level.

## Consequences
- Some tables needed extra unique keys that the logical model did not spell out (for example `rate_plan (tenant_id, property_id, id)`) - recorded as implementation repairs.
- Every FK is indexed with `tenant_id` leading.
- Inserts must carry the correct `tenant_id`; the application always derives it server-side.
