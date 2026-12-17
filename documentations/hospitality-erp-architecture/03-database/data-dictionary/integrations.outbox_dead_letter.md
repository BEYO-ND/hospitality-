# `integrations.outbox_dead_letter`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `integrations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `event_id` | `uuid` | Yes | FK → `integrations.outbox_event.event_id` |
| `tenant_id` | `uuid` | Yes | — |
| `reason` | `text` | Yes | Dead-letter cause |
| `dead_lettered_at` | `timestamptz` | Yes | — |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)`.
**Constraints:** `uq_outbox_dead_letter_event (tenant_id, event_id)`; `uq_outbox_dead_letter_tenant_id (tenant_id, id)` for composite FKs.
**Indexes:** primary key; `ix_outbox_dead_letter_event (tenant_id, event_id)`.
**Relationships:** N:1 outbox event.
**Business rules:** One dead-letter row exists per failed event. The original outbox row keeps its status; it is not edited or deleted.
