# `integrations.webhook_endpoint`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `integrations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `integration_connection_id` | `uuid` | Yes | FK → `integrations.integration_connection.id` |
| `endpoint_url` | `varchar(500)` | Yes | — |
| `secret_ref` | `varchar(255)` | Yes | Secret object key; required when `is_active` is true |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, integration_connection_id) → integrations.integration_connection(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_webhook_endpoint_url (tenant_id, endpoint_url)`; `uq_webhook_endpoint_tenant_id (tenant_id, id)` for composite FKs; `ck_webhook_endpoint_secret (is_active = false OR secret_ref IS NOT NULL)`.
**Indexes:** primary key; `ix_webhook_endpoint_connection (tenant_id, integration_connection_id)`; `ix_webhook_endpoint_active (tenant_id, is_active)`.
**Relationships:** N:1 integration connection; 1:N webhook deliveries.
**Business rules:** Endpoint URLs are stored as text. No provider credentials are stored.
