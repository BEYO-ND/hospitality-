# `billing.saas_invoice`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `subscription_id` | `uuid` | Yes | FK → `tenancy.subscription.id` (DB-01) |
| `billing_period_id` | `uuid` | Yes | FK → `billing.billing_period.id` |
| `invoice_number` | `varchar(60)` | Yes | Unique within tenant |
| `invoice_type` | `varchar(30)` | Yes | `regular`, `adjustment`, `credit` |
| `issue_date` | `date` | Yes | — |
| `due_date` | `date` | No | — |
| `subtotal_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `tax_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `total_amount` | `numeric(18,4)` | Yes | `subtotal_amount + tax_amount` |
| `amount_paid` | `numeric(18,4)` | Yes | Maintained from allocations |
| `balance_amount` | `numeric(18,4)` | Yes | `total_amount - amount_paid` |
| `status` | `varchar(20)` | Yes | `draft`, `issued`, `partially_paid`, `paid`, `overdue`, `void`, `written_off` |
| `issued_at` | `timestamptz` | No | — |
| `paid_at` | `timestamptz` | No | — |
| `voided_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, subscription_id) → tenancy.subscription(tenant_id, id)`; `(tenant_id, billing_period_id) → billing.billing_period(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_saas_invoice_number (tenant_id, invoice_number)`; `uq_saas_invoice_tenant_id (tenant_id, id)` for composite FKs; `uq_saas_invoice_scope_id (tenant_id, billing_period_id, id)` for composite FKs; partial unique `uq_saas_regular_invoice_period (tenant_id, subscription_id, billing_period_id) WHERE invoice_type = 'regular'`; `ck_saas_invoice_type`; `ck_saas_invoice_dates (due_date IS NULL OR due_date >= issue_date)`; `ck_saas_invoice_amounts (subtotal_amount >= 0 AND tax_amount >= 0 AND amount_paid >= 0 AND total_amount = subtotal_amount + tax_amount AND balance_amount = total_amount - amount_paid AND balance_amount >= 0)`; `ck_saas_invoice_issue (status = 'draft' OR issued_at IS NOT NULL)`; `ck_saas_invoice_paid (status <> 'paid' OR (paid_at IS NOT NULL AND balance_amount = 0))`; `ck_saas_invoice_void (status <> 'void' OR voided_at IS NOT NULL)`; `ck_saas_invoice_status`.
**Indexes:** primary key; `ix_saas_invoice_period (tenant_id, billing_period_id, status)`; `ix_saas_invoice_subscription (tenant_id, subscription_id, issue_date DESC)`; `ix_saas_invoice_status (tenant_id, status, due_date)`.
**Relationships:** N:1 tenant subscription and billing period; 1:N lines and payment allocations.
**Business rules:** One regular SaaS invoice per subscription per billing period is enforced by `uq_saas_regular_invoice_period`; adjustment and credit invoices may share the period. A regular invoice combines base, property, module and usage lines so R-06 is represented on one document. Amounts are always in the tenant currency with no FX (R-07). The tenant currency cannot change after the first issued SaaS invoice. Issued invoices are immutable; corrections use a separate `adjustment` or `credit` invoice. This is not a hotel folio or finance document.
