# ADR 0005 - Platform-scope audit policies

**Status:** Accepted

## Context
The audit log holds tenant rows (`tenant_id` set) and platform rows (`tenant_id` NULL for platform-admin actions). A tenant-only RLS policy cannot insert platform rows, and `INSERT ... RETURNING` also needs a SELECT policy.

## Decision
- The tenant policy uses `NULLIF(current_setting('app.tenant_id', true), '')::uuid`, so a missing setting means "no rows" instead of an error.
- Platform INSERT and SELECT policies allow `tenant_id IS NULL` only when `app.user_id` identifies an active `platform_admin`.
- Platform endpoints set `app.user_id` transaction-locally before writing audit rows.

## Consequences
- Platform actions are audited without disabling RLS.
- Platform audit reads require the platform-admin context.
