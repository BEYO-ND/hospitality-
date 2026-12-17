# `notifications.notification_template`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `notifications`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(60)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `channel` | `varchar(20)` | Yes | `email`, `sms` |
| `subject_template` | `text` | Yes | — |
| `body_template` | `text` | Yes | — |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_notification_template_code (tenant_id, code)`; `uq_notification_template_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_template_channel (channel IN ('email','sms'))`.
**Indexes:** primary key; `ix_notification_template_code (tenant_id, code)`.
**Relationships:** 1:N notifications.
**Business rules:** Templates are tenant-defined. No provider-specific template rendering is stored.
