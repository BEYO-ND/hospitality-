# `billing.usage_record`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `billing_period_id` | `uuid` | Yes | FK → `billing.billing_period.id` |
| `metric_id` | `uuid` | Yes | FK → `platform.usage_metric.id` |
| `property_id` | `uuid` | No | Null = tenant-wide event |
| `event_id` | `uuid` | Yes | FK → `integrations.outbox_event(tenant_id, event_id)` (DB-15) |
| `event_type` | `varchar(120)` | Yes | Snapshot of outbox `event_type` |
| `aggregate_type` | `varchar(80)` | Yes | Source aggregate type |
| `aggregate_id` | `uuid` | Yes | Source aggregate id |
| `occurred_at` | `timestamptz` | Yes | From the event envelope |
| `quantity` | `numeric(18,4)` | Yes | Default `1`; unit from the metric |
| `unit` | `varchar(40)` | Yes | Snapshot of `platform.usage_metric.unit` |
| `status` | `varchar(20)` | Yes | `captured`, `aggregated`, `billed`, `excluded`, `credited` |
| `exclusion_reason` | `text` | No | Required when status is `excluded` |
| `created_by` | `uuid` | No | System consumer when null; FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, billing_period_id) → billing.billing_period(tenant_id, id)`; `metric_id → platform.usage_metric(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_usage_record_event (tenant_id, event_id)`; `uq_usage_record_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_record_quantity (quantity > 0)`; `ck_usage_record_exclude (status <> 'excluded' OR exclusion_reason IS NOT NULL)`; `ck_usage_record_status`. Application-enforced invariants: `event_type` must equal `platform.usage_metric.event_type`; the metric must be billable; `billing_period_id` is derived from `occurred_at` in the tenant timezone; an `excluded` record does not enter a summary.
**Indexes:** primary key; `ix_usage_record_event (tenant_id, event_id)`; `ix_usage_record_period_metric (tenant_id, billing_period_id, metric_id)`; `ix_usage_record_property (tenant_id, property_id, occurred_at DESC)`.
**Relationships:** N:1 billing period, usage metric, optional property; 1:N usage adjustments through its summary.
**Business rules:** Exactly one append-only row exists per billable outbox event; duplicate delivery is rejected by `uq_usage_record_event`. This implements R-14. Once status is `aggregated` or `billed`, the row is immutable; corrections use `billing.usage_adjustment`. No external metering service or direct write from a business module to this table is allowed; only the internal outbox consumer creates rows. `event_id` references `integrations.outbox_event(tenant_id, event_id)`.
