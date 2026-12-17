# `tenancy.subscription`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `tenancy`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | FK → `tenancy.tenant.id` |
| `plan_id` | `uuid` | Yes | FK → `platform.plan.id` |
| `status` | `varchar(20)` | Yes | `trial`, `active`, `suspended`, `cancelled`, `expired` |
| `billing_interval` | `varchar(20)` | Yes | Snapshot from plan |
| `base_amount` | `numeric(18,4)` | Yes | Tenant currency (R-07) |
| `currency_code` | `char(3)` | Yes | Snapshot of tenant currency at signing |
| `start_date` | `date` | Yes | — |
| `end_date` | `date` | No | Null for open-ended |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** tenant_id, plan_id, created_by.
**Constraints:** `uq_subscription_tenant_id (tenant_id, id)` for composite FKs; `ck_subscription_dates (end_date IS NULL OR end_date >= start_date)`; `ck_subscription_status`.
**Indexes:** primary key; partial unique `uq_subscription_active (tenant_id) WHERE status IN ('trial','active')`; `ix_subscription_plan (plan_id)`.
**Relationships:** N:1 tenant, N:1 plan, 1:N property fees, 1:N module subscriptions, 1:N changes, 1:N SaaS invoices.
**Business rules:** Exactly one active/trial subscription per tenant. SaaS invoices are issued from `billing`, never from hotel folios. Amounts are snapshots; plan price changes do not rewrite existing subscriptions.
