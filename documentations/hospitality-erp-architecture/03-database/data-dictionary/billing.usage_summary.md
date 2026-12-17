# `billing.usage_summary`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `billing_period_id` | `uuid` | Yes | FK → `billing.billing_period.id` |
| `metric_id` | `uuid` | Yes | FK → `platform.usage_metric.id` |
| `property_id` | `uuid` | No | Null = tenant-wide bucket |
| `usage_rate_id` | `uuid` | Yes | FK → `billing.usage_rate.id` |
| `event_count` | `integer` | Yes | Number of included usage records |
| `quantity` | `numeric(18,4)` | Yes | Sum of included record quantities |
| `unit` | `varchar(40)` | Yes | From the metric |
| `rate_snapshot` | `numeric(18,4)` | Yes | Immutable rate used |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `draft`, `finalized`, `billed`, `credited` |
| `finalized_at` | `timestamptz` | No | — |
| `billed_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | No | System job when null; FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, billing_period_id) → billing.billing_period(tenant_id, id)`; `metric_id → platform.usage_metric(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, usage_rate_id) → billing.usage_rate(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_usage_summary (tenant_id, billing_period_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), metric_id)`; `uq_usage_summary_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_summary_totals (event_count >= 0 AND quantity >= 0 AND rate_snapshot >= 0 AND amount >= 0)`; `ck_usage_summary_finalize (status IN ('draft','finalized','billed','credited'))`; `ck_usage_summary_billed (status NOT IN ('billed','credited') OR (finalized_at IS NOT NULL AND billed_at IS NOT NULL))`. Application-enforced invariant: sums match included, non-excluded `billing.usage_record` rows for the same period, metric and property bucket.
**Indexes:** primary key; `ix_usage_summary_period (tenant_id, billing_period_id, status)`; `ix_usage_summary_metric (tenant_id, metric_id, billing_period_id)`; `ix_usage_summary_property (tenant_id, property_id, billing_period_id)`.
**Relationships:** N:1 billing period, metric, optional property, usage rate; 1:N usage adjustments; N:1 optional SaaS invoice line.
**Business rules:** This is the monthly aggregate required by R-14. A tenant-wide bucket is represented by `property_id = NULL`; the expression unique index prevents overlap with a property-specific bucket. A `finalized` or `billed` summary is immutable; later corrections are separate `billing.usage_adjustment` rows. Only one base `usage` invoice line may consume a summary.
