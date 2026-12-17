# `integrations.webhook_delivery`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `integrations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `event_id` | `uuid` | Yes | FK → `integrations.outbox_event.event_id` |
| `endpoint_id` | `uuid` | Yes | FK → `integrations.webhook_endpoint.id` |
| `status` | `varchar(20)` | Yes | `pending`, `succeeded`, `failed` |
| `attempts` | `integer` | Yes | Default `0` |
| `last_attempt_at` | `timestamptz` | No | — |
| `response_status_code` | `integer` | No | — |
| `response_body` | `text` | No | Provider response body, if available |
| `created_at` | `timestamptz` | Yes | — |
| `updated_at` | `timestamptz` | Yes | — |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)`; `(tenant_id, endpoint_id) → integrations.webhook_endpoint(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_webhook_delivery (tenant_id, event_id, endpoint_id)`; `uq_webhook_delivery_tenant_id (tenant_id, id)` for composite FKs; `ck_webhook_delivery_status (status IN ('pending','succeeded','failed'))`; `ck_webhook_delivery_attempts (attempts >= 0)`.
**Indexes:** primary key; `ix_webhook_delivery_event (tenant_id, event_id)`; `ix_webhook_delivery_endpoint (tenant_id, endpoint_id)`.
**Relationships:** N:1 outbox event, N:1 webhook endpoint.
**Business rules:** One delivery row per outbox event and webhook endpoint; duplicate webhooks are idempotent by this key. Status is `succeeded` only when the provider confirms the event; failures can be retried through the outbox retry mechanism.
