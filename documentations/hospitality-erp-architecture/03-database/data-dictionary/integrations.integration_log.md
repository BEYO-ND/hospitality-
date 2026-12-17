# `integrations.integration_log`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `integrations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `integration_connection_id` | `uuid` | Yes | FK → `integrations.integration_connection.id` |
| `action` | `varchar(120)` | Yes | e.g. `connect`, `health_check`, `sync` |
| `target_type` | `varchar(80)` | No | Target aggregate type; null for connection-only actions |
| `target_id` | `uuid` | No | Target aggregate id |
| `status` | `varchar(20)` | Yes | `success`, `failure` |
| `message` | `text` | Yes | — |
| `occurred_at` | `timestamptz` | Yes | — |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, integration_connection_id) → integrations.integration_connection(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_integration_log (tenant_id, integration_connection_id, action, occurred_at)`; `uq_integration_log_tenant_id (tenant_id, id)` for composite FKs; `ck_integration_log_status (status IN ('success','failure'))`; `ck_integration_log_target ((target_type IS NULL) OR (target_id IS NOT NULL))`.
**Indexes:** primary key; `ix_integration_log_connection (tenant_id, integration_connection_id)`.
**Relationships:** N:1 integration connection.
**Business rules:** Append-only. One row records one completed or failed integration action.
