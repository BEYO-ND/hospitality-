# `audit.platform_audit_log`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `audit`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | No | Nullable for cross-tenant/platform actions |
| `action_code` | `varchar(120)` | Yes | e.g. `tenant.settings.change` |
| `resource_type` | `varchar(120)` | No | Logical type; null for global actions |
| `resource_id` | `uuid` | No | Target aggregate; null for global actions |
| `actor_id` | `uuid` | No | FK → `identity.user.id` |
| `performed_at` | `timestamptz` | Yes | — |
| `result` | `varchar(20)` | Yes | `success`, `failure` |
| `details` | `jsonb` | No | Default `{}` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** Cross-cutting · **Tenant-owned:** Nullable tenant scope · **PK:** `id uuid`
**FKs:** `actor_id → identity.user(id)`.
**Constraints:** `ck_platform_audit_result (result IN ('success','failure'))`; application-enforced: `actor_id` is required for tenant-scoped or resource-scoped actions.
**Indexes:** primary key; `ix_platform_audit_log_tenant (tenant_id)`; `ix_platform_audit_log_actor (actor_id)`.
**Relationships:** N:1 global user; optional tenant.
**Business rules:** Audit rows are append-only and immutable. Platform-admin actions are recorded here even though the action is outside tenant scope. Tenant actions carry `tenant_id`.
