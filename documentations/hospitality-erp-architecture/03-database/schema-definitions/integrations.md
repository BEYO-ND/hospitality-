# Logical Model — Notifications, Integrations, Outbox and Audit (C15)

**Document ID:** DB-15
**Status:** Logical model for review. ERD C15 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This logical model owns the transactional outbox, dead-letter state, integration connection registry, webhook endpoints and deliveries, integration logs, background jobs, notification templates, notifications, notification deliveries and the platform audit log. Business modules publish domain events to `integrations.outbox_event` in the same transaction as their business writes. Consumers are idempotent on `event_id` (BR-INT-09). The standard event envelope is defined in `00-database-conventions.md` and includes `event_id`, `event_type`, `event_version`, `tenant_id`, `property_id` where applicable, `occurred_at`, `aggregate_type`, `aggregate_id`, `correlation_id` and `payload`. External technical systems are infrastructure: payment processors, banks, email/SMS providers, object storage and webhooks. This schema stores connection configuration, endpoint references and delivery attempts; it does not call external providers or store provider credentials. No external business-platform integration, QR/RFID or third-party business integration is modelled. Notifications are delivered through tenant-defined templates and internal notification records only; no email/SMS provider call is written to this schema. Audit rows are append-only. Reports remain derived read models (R-18 remains proposed).

---

## 1. `integrations.outbox_event`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `event_id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `event_id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `event_type` | `varchar(120)` | Yes | Stable domain event type, e.g. `reservation.confirmed` |
| `event_version` | `integer` | Yes | Default `1` |
| `property_id` | `uuid` | No | Set where the event is property-scoped |
| `occurred_at` | `timestamptz` | Yes | — |
| `aggregate_type` | `varchar(80)` | Yes | Source aggregate type, e.g. `reservation` |
| `aggregate_id` | `uuid` | Yes | Source aggregate id |
| `correlation_id` | `uuid` | No | Optional logical correlation to another event |
| `payload` | `jsonb` | Yes | Default `{}` |
| `status` | `varchar(20)` | Yes | `pending`, `published`, `failed`, `dead_letter` |
| `published_at` | `timestamptz` | No | — |
| `attempts` | `integer` | Yes | Default `0` |
| `next_attempt_at` | `timestamptz` | No | Set for failed events awaiting retry |
| `dead_letter_reason` | `text` | No | Required when status is `dead_letter` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_outbox_event (tenant_id, event_id)`; `uq_outbox_event_tenant_id (tenant_id, id)` for composite FKs; `ck_outbox_event_version (event_version > 0)`; `ck_outbox_event_attempts (attempts >= 0)`; `ck_outbox_event_status (status IN ('pending','published','failed','dead_letter'))`; `ck_outbox_event_published (status <> 'published' OR published_at IS NOT NULL)`; `ck_outbox_event_dead_letter (status <> 'dead_letter' OR dead_letter_reason IS NOT NULL)`; `ck_outbox_event_retry (status <> 'failed' OR next_attempt_at IS NOT NULL)`.
**Indexes:** primary key; `ix_outbox_event_tenant (tenant_id)`; `ix_outbox_event_status (tenant_id, status)`; `ix_outbox_event_property (tenant_id, property_id)`; `ix_outbox_event_attempts (tenant_id, attempts)`.
**Relationships:** N:1 tenant, optional property; 1:N dead letters and webhook deliveries.
**Business rules:** This is the single transactional outbox record. Consumers deduplicate on `event_id`; a duplicate delivery never creates a second effect. Failed events can retry via `attempts` and `next_attempt_at`; after the retry limit they move to `integrations.outbox_dead_letter`. Events never cross tenant boundaries.

---

## 2. `integrations.outbox_dead_letter`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `event_id` | `uuid` | Yes | FK → `integrations.outbox_event.event_id` |
| `tenant_id` | `uuid` | Yes | — |
| `reason` | `text` | Yes | Dead-letter cause |
| `dead_lettered_at` | `timestamptz` | Yes | — |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)`.
**Constraints:** `uq_outbox_dead_letter_event (tenant_id, event_id)`; `uq_outbox_dead_letter_tenant_id (tenant_id, id)` for composite FKs.
**Indexes:** primary key; `ix_outbox_dead_letter_event (tenant_id, event_id)`.
**Relationships:** N:1 outbox event.
**Business rules:** One dead-letter row exists per failed event. The original outbox row keeps its status; it is not edited or deleted.

---

## 3. `integrations.integration_connection`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `provider` | `varchar(60)` | Yes | Technical provider, e.g. `payment_processor`, `bank`, `email_sms`, `object_storage` |
| `name` | `varchar(160)` | Yes | Connection name |
| `is_active` | `boolean` | Yes | Default `true` |
| `config` | `jsonb` | Yes | Non-secret connection settings |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_integration_connection (tenant_id, provider, name)`; `uq_integration_connection_tenant_id (tenant_id, id)` for composite FKs.
**Indexes:** primary key; `ix_integration_connection_tenant (tenant_id, provider)`.
**Relationships:** N:1 tenant; 1:N webhook endpoints.
**Business rules:** Configuration is tenant-scoped. Secrets are not stored here; webhook endpoints use a secret reference.

---

## 4. `integrations.webhook_endpoint`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `integration_connection_id` | `uuid` | Yes | FK → `integrations.integration_connection.id` |
| `endpoint_url` | `varchar(500)` | Yes | — |
| `secret_ref` | `varchar(255)` | Yes | Secret object key; required when `is_active` is true |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, integration_connection_id) → integrations.integration_connection(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_webhook_endpoint_url (tenant_id, endpoint_url)`; `uq_webhook_endpoint_tenant_id (tenant_id, id)` for composite FKs; `ck_webhook_endpoint_secret (is_active = false OR secret_ref IS NOT NULL)`.
**Indexes:** primary key; `ix_webhook_endpoint_connection (tenant_id, integration_connection_id)`; `ix_webhook_endpoint_active (tenant_id, is_active)`.
**Relationships:** N:1 integration connection; 1:N webhook deliveries.
**Business rules:** Endpoint URLs are stored as text. No provider credentials are stored.

---

## 5. `integrations.webhook_delivery`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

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

**FKs:** `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)`; `(tenant_id, endpoint_id) → integrations.webhook_endpoint(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_webhook_delivery (tenant_id, event_id, endpoint_id)`; `uq_webhook_delivery_tenant_id (tenant_id, id)` for composite FKs; `ck_webhook_delivery_status (status IN ('pending','succeeded','failed'))`; `ck_webhook_delivery_attempts (attempts >= 0)`.
**Indexes:** primary key; `ix_webhook_delivery_event (tenant_id, event_id)`; `ix_webhook_delivery_endpoint (tenant_id, endpoint_id)`.
**Relationships:** N:1 outbox event, N:1 webhook endpoint.
**Business rules:** One delivery row per outbox event and webhook endpoint; duplicate webhooks are idempotent by this key. Status is `succeeded` only when the provider confirms the event; failures can be retried through the outbox retry mechanism.

---

## 6. `integrations.integration_log`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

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

**FKs:** `(tenant_id, integration_connection_id) → integrations.integration_connection(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_integration_log (tenant_id, integration_connection_id, action, occurred_at)`; `uq_integration_log_tenant_id (tenant_id, id)` for composite FKs; `ck_integration_log_status (status IN ('success','failure'))`; `ck_integration_log_target ((target_type IS NULL) OR (target_id IS NOT NULL))`.
**Indexes:** primary key; `ix_integration_log_connection (tenant_id, integration_connection_id)`.
**Relationships:** N:1 integration connection.
**Business rules:** Append-only. One row records one completed or failed integration action.

---

## 7. `integrations.background_job`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `job_type` | `varchar(80)` | Yes | e.g. `outbox_dispatcher`, `reporting_projection`, `notification_sender` |
| `schedule` | `varchar(160)` | Yes | Cron-like expression or explicit schedule; stored as text |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `last_run_at` | `timestamptz` | No | — |
| `next_run_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_background_job (tenant_id, job_type)`; `uq_background_job_tenant_id (tenant_id, id)` for composite FKs; `ck_background_job_status (status IN ('active','inactive'))`.
**Indexes:** primary key; `ix_background_job_tenant (tenant_id, status)`.
**Relationships:** N:1 tenant.
**Business rules:** Background jobs are tenant-scoped configuration; job execution is an application concern, not a stored business effect.

---

## 8. `notifications.notification_template`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_notification_template_code (tenant_id, code)`; `uq_notification_template_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_template_channel (channel IN ('email','sms'))`.
**Indexes:** primary key; `ix_notification_template_code (tenant_id, code)`.
**Relationships:** 1:N notifications.
**Business rules:** Templates are tenant-defined. No provider-specific template rendering is stored.

---

## 9. `notifications.notification`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, template_id) → notifications.notification_template(tenant_id, id)`; `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)` if set; `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_notification_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_status (status IN ('draft','queued','sent','failed','dead_letter'))`.
**Indexes:** primary key; `ix_notification_template (tenant_id, template_id)`; `ix_notification_event (tenant_id, event_id)`.
**Relationships:** N:1 template, optional N:1 outbox event.
**Business rules:** A notification is derived from a template and may be linked to an outbox event. The template channel must be `email` or `sms`; notifications are tenant-scoped. A notification delivery uses the same channel as its notification's template.

---

## 10. `notifications.notification_delivery`

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`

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

**FKs:** `(tenant_id, notification_id) → notifications.notification(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_notification_delivery (tenant_id, notification_id, channel)`; `uq_notification_delivery_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_delivery_status (status IN ('pending','sent','failed','dead_letter'))`; `ck_notification_delivery_attempts (attempts >= 0)`; `ck_notification_delivery_dead_letter (status <> 'dead_letter' OR error_reason IS NOT NULL)`.
**Indexes:** primary key; `ix_notification_delivery_notification (tenant_id, notification_id)`.
**Relationships:** N:1 notification.
**Business rules:** One delivery row per notification and channel. A delivered notification has `status = 'sent'` and `delivered_at IS NOT NULL`.

---

## 11. `audit.platform_audit_log`

**Owner:** Cross-cutting · **Tenant-owned:** Nullable tenant scope · **PK:** `id uuid`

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

**FKs:** `actor_id → identity.user(id)`.
**Constraints:** `ck_platform_audit_result (result IN ('success','failure'))`; application-enforced: `actor_id` is required for tenant-scoped or resource-scoped actions.
**Indexes:** primary key; `ix_platform_audit_log_tenant (tenant_id)`; `ix_platform_audit_log_actor (actor_id)`.
**Relationships:** N:1 global user; optional tenant.
**Business rules:** Audit rows are append-only and immutable. Platform-admin actions are recorded here even though the action is outside tenant scope. Tenant actions carry `tenant_id`.

---

## 12. Review checklist for C15

- [x] Defines the transactional outbox with the standard event envelope required by BR-INT-08.
- [x] Defines dead-letter handling and idempotency on `event_id` (BR-INT-09).
- [x] Defines integration connection registry, webhook endpoints and webhook deliveries.
- [x] Defines integration logs for connection and sync actions.
- [x] Defines background job configuration for dispatcher, projection and notification jobs.
- [x] Defines tenant notification templates, notifications and notification delivery attempts.
- [x] Defines the platform audit log and makes it append-only.
- [x] Adds the tenant-aware outbox key required by DB-14 for `billing.usage_record.event_id`.
- [x] Keeps external provider calls and credentials outside the database model.
- [x] Keeps notifications internal and template-driven; no direct email/SMS provider call is stored.
- [x] No external business-platform integration, QR/RFID or third-party business integration is modelled.
- [x] All tenant-owned rows carry `tenant_id`; RLS and application authorization remain the enforcement mechanism.
- [x] Reports remain derived read models; no operational report table is created (R-18 proposed).
- [ ] Entity names approved before C15 ERD is drawn.
