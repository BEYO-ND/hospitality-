# `notifications.notification_delivery`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `notifications`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `notification_id` | `uuid` | Yes | FK → `notifications.notification.id` |
| `channel` | `varchar(20)` | Yes | `email`, `sms` |
| `status` | `varchar(20)` | Yes | `pending`, `sent`, `failed`, `dead_letter` |
| `attempts` | `integer` | Yes | Default `0` |
| `delivered_at` | `timestamptz` | No | — |
| `error_reason` | `text` | No | Required when status is `dead_letter` |
| `created_at` | `timestamptz` | Yes | — |
| `updated_at` | `timestamptz` | Yes | — |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, notification_id) → notifications.notification(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_notification_delivery (tenant_id, notification_id, channel)`; `uq_notification_delivery_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_delivery_status (status IN ('pending','sent','failed','dead_letter'))`; `ck_notification_delivery_attempts (attempts >= 0)`; `ck_notification_delivery_dead_letter (status <> 'dead_letter' OR error_reason IS NOT NULL)`.
**Indexes:** primary key; `ix_notification_delivery_notification (tenant_id, notification_id)`.
**Relationships:** N:1 notification.
**Business rules:** One delivery row per notification and channel. A delivered notification has `status = 'sent'` and `delivered_at IS NOT NULL`.
