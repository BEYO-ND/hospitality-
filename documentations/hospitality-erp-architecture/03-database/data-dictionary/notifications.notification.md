# `notifications.notification`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `notifications`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `template_id` | `uuid` | Yes | FK → `notifications.notification_template(tenant_id, id)` |
| `event_id` | `uuid` | No | Optional source outbox event; FK to outbox event |
| `recipient_code` | `varchar(160)` | Yes | Recipient identifier in the template domain |
| `payload` | `jsonb` | Yes | Default `{}` |
| `status` | `varchar(20)` | Yes | `draft`, `queued`, `sent`, `failed`, `dead_letter` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, template_id) → notifications.notification_template(tenant_id, id)`; `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)` if set; `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_notification_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_status (status IN ('draft','queued','sent','failed','dead_letter'))`.
**Indexes:** primary key; `ix_notification_template (tenant_id, template_id)`; `ix_notification_event (tenant_id, event_id)`.
**Relationships:** N:1 template, optional N:1 outbox event.
**Business rules:** A notification is derived from a template and may be linked to an outbox event. The template channel must be `email` or `sms`; notifications are tenant-scoped. A notification delivery uses the same channel as its notification's template.
