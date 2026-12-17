# `billing.billing_period`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `year` | `integer` | Yes | Calendar year per R-08 |
| `month` | `integer` | Yes | `1`–`12` per R-08 |
| `status` | `varchar(20)` | Yes | `open`, `locked`, `closed` |
| `locked_at` | `timestamptz` | No | — |
| `closed_at` | `timestamptz` | No | — |
| `closed_by` | `uuid` | No | FK → `identity.user.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `closed_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_billing_period (tenant_id, year, month)`; `uq_billing_period_tenant_id (tenant_id, id)` for composite FKs; `ck_billing_period_month (month BETWEEN 1 AND 12)`; `ck_billing_period_lock (status <> 'locked' OR locked_at IS NOT NULL)`; `ck_billing_period_close (status <> 'closed' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL))`; `ck_billing_period_status`.
**Indexes:** primary key; `ix_billing_period_tenant (tenant_id, year, month)`.
**Relationships:** N:1 tenant; 1:N usage records, usage summaries and SaaS invoices.
**Business rules:** Each tenant has exactly one period per calendar month. `locked` stops new usage finalization; `closed` stops invoice issue and payment allocation. Reopening is an audited administrative action, not a silent edit. This period is the SaaS billing period, distinct from `finance.financial_period`.
