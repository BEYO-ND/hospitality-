# `integrations.integration_connection`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `integrations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `provider` | `varchar(60)` | Yes | Technical provider, e.g. `payment_processor`, `bank`, `email_sms`, `object_storage` |
| `name` | `varchar(160)` | Yes | Connection name |
| `is_active` | `boolean` | Yes | Default `true` |
| `config` | `jsonb` | Yes | Non-secret connection settings |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_integration_connection (tenant_id, provider, name)`; `uq_integration_connection_tenant_id (tenant_id, id)` for composite FKs.
**Indexes:** primary key; `ix_integration_connection_tenant (tenant_id, provider)`.
**Relationships:** N:1 tenant; 1:N webhook endpoints.
**Business rules:** Configuration is tenant-scoped. Secrets are not stored here; webhook endpoints use a secret reference.
