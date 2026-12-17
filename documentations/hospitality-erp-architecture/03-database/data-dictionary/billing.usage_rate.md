# `billing.usage_rate`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `metric_id` | `uuid` | Yes | FK → `platform.usage_metric.id` (DB-01) |
| `property_id` | `uuid` | No | Null = tenant-wide rate |
| `unit_price_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `metric_id → platform.usage_metric(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_usage_rate (tenant_id, metric_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `uq_usage_rate_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_rate_amount (unit_price_amount >= 0)`; `ck_usage_rate_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_usage_rate_status`. Application-enforced invariant: only billable metrics from `platform.usage_metric` may have an active rate.
**Indexes:** primary key; `ix_usage_rate_metric (tenant_id, metric_id, effective_from DESC)`; `ix_usage_rate_property (tenant_id, property_id)`.
**Relationships:** N:1 usage metric, optional property; 1:N usage summaries.
**Business rules:** Rates are tenant-negotiated; `platform.usage_metric` carries only the global metric definition. A property-specific rate overrides the tenant-wide rate for that property. Rate rows are effective-dated and never deleted; an edited price closes the old row and adds a new one.
