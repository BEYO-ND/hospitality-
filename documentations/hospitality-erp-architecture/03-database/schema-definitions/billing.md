# Logical Model — SaaS Billing (C14)

**Document ID:** DB-14
**Status:** Logical model for review. ERD C14 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This schema owns SaaS billing only: billing periods, usage rates, one usage record per billable business event, monthly usage summaries, usage adjustments, SaaS tax rules, subscription invoices, invoice lines and subscription payments. R-06 applies: charges are base subscription + per-property + optional modules + metered usage. R-14 applies: usage is captured from internal `integrations.outbox_event` business events, never from an external metering service, then aggregated monthly by tenant, property and metric. SaaS invoices and payments are a separate ledger; there are no FKs to `guests.folio`, `finance.journal_entry`, `finance.payment` or any hotel operational accounting table. Amounts are in the tenant currency with no per-row currency column and no FX (R-07). R-08 fixes 12 calendar months per year; custom fiscal years and period 13 are excluded. Tax rules are generic tenant-defined configuration with no seeded jurisdiction (R-09). Payment-processor requests and webhook confirmations belong to module N; this schema stores only provider references and statuses. No external business-platform integration, QR/RFID or third-party billing platform is modelled. Reports are derived read models (R-18 remains proposed).

---

## 1. `billing.billing_period`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `closed_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_billing_period (tenant_id, year, month)`; `uq_billing_period_tenant_id (tenant_id, id)` for composite FKs; `ck_billing_period_month (month BETWEEN 1 AND 12)`; `ck_billing_period_lock (status <> 'locked' OR locked_at IS NOT NULL)`; `ck_billing_period_close (status <> 'closed' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL))`; `ck_billing_period_status`.
**Indexes:** primary key; `ix_billing_period_tenant (tenant_id, year, month)`.
**Relationships:** N:1 tenant; 1:N usage records, usage summaries and SaaS invoices.
**Business rules:** Each tenant has exactly one period per calendar month. `locked` stops new usage finalization; `closed` stops invoice issue and payment allocation. Reopening is an audited administrative action, not a silent edit. This period is the SaaS billing period, distinct from `finance.financial_period`.

---

## 2. `billing.usage_rate`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `metric_id → platform.usage_metric(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_usage_rate (tenant_id, metric_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `uq_usage_rate_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_rate_amount (unit_price_amount >= 0)`; `ck_usage_rate_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_usage_rate_status`. Application-enforced invariant: only billable metrics from `platform.usage_metric` may have an active rate.
**Indexes:** primary key; `ix_usage_rate_metric (tenant_id, metric_id, effective_from DESC)`; `ix_usage_rate_property (tenant_id, property_id)`.
**Relationships:** N:1 usage metric, optional property; 1:N usage summaries.
**Business rules:** Rates are tenant-negotiated; `platform.usage_metric` carries only the global metric definition. A property-specific rate overrides the tenant-wide rate for that property. Rate rows are effective-dated and never deleted; an edited price closes the old row and adds a new one.

---

## 3. `billing.usage_record`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, billing_period_id) → billing.billing_period(tenant_id, id)`; `metric_id → platform.usage_metric(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, event_id) → integrations.outbox_event(tenant_id, event_id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_usage_record_event (tenant_id, event_id)`; `uq_usage_record_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_record_quantity (quantity > 0)`; `ck_usage_record_exclude (status <> 'excluded' OR exclusion_reason IS NOT NULL)`; `ck_usage_record_status`. Application-enforced invariants: `event_type` must equal `platform.usage_metric.event_type`; the metric must be billable; `billing_period_id` is derived from `occurred_at` in the tenant timezone; an `excluded` record does not enter a summary.
**Indexes:** primary key; `ix_usage_record_event (tenant_id, event_id)`; `ix_usage_record_period_metric (tenant_id, billing_period_id, metric_id)`; `ix_usage_record_property (tenant_id, property_id, occurred_at DESC)`.
**Relationships:** N:1 billing period, usage metric, optional property; 1:N usage adjustments through its summary.
**Business rules:** Exactly one append-only row exists per billable outbox event; duplicate delivery is rejected by `uq_usage_record_event`. This implements R-14. Once status is `aggregated` or `billed`, the row is immutable; corrections use `billing.usage_adjustment`. No external metering service or direct write from a business module to this table is allowed; only the internal outbox consumer creates rows. `event_id` references `integrations.outbox_event(tenant_id, event_id)`.

---

## 4. `billing.usage_summary`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, billing_period_id) → billing.billing_period(tenant_id, id)`; `metric_id → platform.usage_metric(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, usage_rate_id) → billing.usage_rate(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_usage_summary (tenant_id, billing_period_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), metric_id)`; `uq_usage_summary_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_summary_totals (event_count >= 0 AND quantity >= 0 AND rate_snapshot >= 0 AND amount >= 0)`; `ck_usage_summary_finalize (status IN ('draft','finalized','billed','credited'))`; `ck_usage_summary_billed (status NOT IN ('billed','credited') OR (finalized_at IS NOT NULL AND billed_at IS NOT NULL))`. Application-enforced invariant: sums match included, non-excluded `billing.usage_record` rows for the same period, metric and property bucket.
**Indexes:** primary key; `ix_usage_summary_period (tenant_id, billing_period_id, status)`; `ix_usage_summary_metric (tenant_id, metric_id, billing_period_id)`; `ix_usage_summary_property (tenant_id, property_id, billing_period_id)`.
**Relationships:** N:1 billing period, metric, optional property, usage rate; 1:N usage adjustments; N:1 optional SaaS invoice line.
**Business rules:** This is the monthly aggregate required by R-14. A tenant-wide bucket is represented by `property_id = NULL`; the expression unique index prevents overlap with a property-specific bucket. A `finalized` or `billed` summary is immutable; later corrections are separate `billing.usage_adjustment` rows. Only one base `usage` invoice line may consume a summary.

---

## 5. `billing.usage_adjustment`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `usage_summary_id` | `uuid` | Yes | FK → `billing.usage_summary.id` |
| `reference` | `varchar(120)` | No | Idempotency key from the source job or administrator action |
| `delta_quantity` | `numeric(18,4)` | Yes | Signed; may be `0` when only amount changes |
| `amount` | `numeric(18,4)` | Yes | Signed; tenant currency |
| `reason` | `text` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `applied`, `reversed` |
| `applied_invoice_line_id` | `uuid` | No | FK → `billing.saas_invoice_line.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, usage_summary_id) → billing.usage_summary(tenant_id, id)`; `(tenant_id, applied_invoice_line_id) → billing.saas_invoice_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_usage_adjustment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_usage_adjustment_reference (tenant_id, reference) WHERE reference IS NOT NULL`; `ck_usage_adjustment_nonzero (delta_quantity <> 0 OR amount <> 0)`; `ck_usage_adjustment_applied (status <> 'applied' OR applied_invoice_line_id IS NOT NULL)`; `ck_usage_adjustment_status`.
**Indexes:** primary key; `ix_usage_adjustment_summary (tenant_id, usage_summary_id)`; `ix_usage_adjustment_line (tenant_id, applied_invoice_line_id)`.
**Relationships:** N:1 usage summary; N:1 optional invoice line.
**Business rules:** Append-only and immutable. A reversal is a new row with opposite effect, never an edit or delete. An adjustment is applied as a separate invoice line of type `usage_adjustment`; it never rewrites a finalized summary.

---

## 6. `billing.saas_tax_rule`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Tenant-defined code |
| `name` | `varchar(120)` | Yes | — |
| `rate` | `numeric(12,6)` | Yes | Fraction, e.g. `0.1` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_saas_tax_rule (tenant_id, code, effective_from)`; `uq_saas_tax_rule_tenant_id (tenant_id, id)` for composite FKs; `ck_saas_tax_rate (rate >= 0)`; `ck_saas_tax_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_saas_tax_rule_status`.
**Indexes:** primary key; `ix_saas_tax_rule_code (tenant_id, code, effective_from DESC)`.
**Relationships:** 1:N SaaS invoice lines.
**Business rules:** Generic SaaS-only tax configuration with no country or jurisdiction seed and no hardcoded rate (R-09). This is not the hotel tax framework in `finance`; no finance tax code is referenced because SaaS billing uses a separate ledger (BR-SAS-02). Invoice lines snapshot the applied rate.

---

## 7. `billing.saas_invoice`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, subscription_id) → tenancy.subscription(tenant_id, id)`; `(tenant_id, billing_period_id) → billing.billing_period(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_saas_invoice_number (tenant_id, invoice_number)`; `uq_saas_invoice_tenant_id (tenant_id, id)` for composite FKs; `uq_saas_invoice_scope_id (tenant_id, billing_period_id, id)` for composite FKs; partial unique `uq_saas_regular_invoice_period (tenant_id, subscription_id, billing_period_id) WHERE invoice_type = 'regular'`; `ck_saas_invoice_type`; `ck_saas_invoice_dates (due_date IS NULL OR due_date >= issue_date)`; `ck_saas_invoice_amounts (subtotal_amount >= 0 AND tax_amount >= 0 AND amount_paid >= 0 AND total_amount = subtotal_amount + tax_amount AND balance_amount = total_amount - amount_paid AND balance_amount >= 0)`; `ck_saas_invoice_issue (status = 'draft' OR issued_at IS NOT NULL)`; `ck_saas_invoice_paid (status <> 'paid' OR (paid_at IS NOT NULL AND balance_amount = 0))`; `ck_saas_invoice_void (status <> 'void' OR voided_at IS NOT NULL)`; `ck_saas_invoice_status`.
**Indexes:** primary key; `ix_saas_invoice_period (tenant_id, billing_period_id, status)`; `ix_saas_invoice_subscription (tenant_id, subscription_id, issue_date DESC)`; `ix_saas_invoice_status (tenant_id, status, due_date)`.
**Relationships:** N:1 tenant subscription and billing period; 1:N lines and payment allocations.
**Business rules:** One regular SaaS invoice per subscription per billing period is enforced by `uq_saas_regular_invoice_period`; adjustment and credit invoices may share the period. A regular invoice combines base, property, module and usage lines so R-06 is represented on one document. Amounts are always in the tenant currency with no FX (R-07). The tenant currency cannot change after the first issued SaaS invoice. Issued invoices are immutable; corrections use a separate `adjustment` or `credit` invoice. This is not a hotel folio or finance document.

---

## 8. `billing.saas_invoice_line`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `invoice_id` | `uuid` | Yes | FK → `billing.saas_invoice.id` |
| `line_no` | `integer` | Yes | — |
| `line_type` | `varchar(30)` | Yes | `base`, `property_fee`, `module_fee`, `usage`, `usage_adjustment`, `credit`, `manual_adjustment` |
| `description` | `varchar(255)` | Yes | Snapshot text |
| `quantity` | `numeric(18,4)` | Yes | Default `1` |
| `unit_rate` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency; may be negative for credits |
| `tax_rule_id` | `uuid` | No | FK → `billing.saas_tax_rule.id` |
| `tax_rate` | `numeric(12,6)` | Yes | Snapshot; default `0` |
| `tax_amount` | `numeric(18,4)` | Yes | Snapshot; default `0` |
| `source_property_id` | `uuid` | No | Property-fee source |
| `source_module_id` | `uuid` | No | Module-fee source; FK → `platform.module.id` |
| `usage_summary_id` | `uuid` | No | Usage or usage-adjustment source |
| `service_start_date` | `date` | No | — |
| `service_end_date` | `date` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, invoice_id) → billing.saas_invoice(tenant_id, id)`; `(tenant_id, tax_rule_id) → billing.saas_tax_rule(tenant_id, id)`; `(tenant_id, source_property_id) → property.property(tenant_id, id)`; `source_module_id → platform.module(id)`; `(tenant_id, usage_summary_id) → billing.usage_summary(tenant_id, id)`.
**Constraints:** `uq_saas_invoice_line_tenant_id (tenant_id, id)` for composite FKs; `uq_saas_invoice_line (tenant_id, invoice_id, line_no)`; partial unique `uq_invoice_usage_summary (tenant_id, usage_summary_id) WHERE line_type = 'usage'`; `ck_saas_invoice_line_type`; `ck_saas_invoice_line_totals (quantity >= 0 AND unit_rate >= 0 AND tax_rate >= 0 AND tax_amount >= 0)`; `ck_saas_invoice_line_service_dates (service_end_date IS NULL OR service_start_date IS NULL OR service_end_date >= service_start_date)`; application-enforced invariant: `amount = quantity * unit_rate` except for `credit` and `usage_adjustment` lines, and line sources match `line_type` (`base` has no source, `property_fee` requires `source_property_id`, `module_fee` requires `source_module_id`, `usage`/`usage_adjustment` requires `usage_summary_id`).
**Indexes:** primary key; `ix_saas_invoice_line_invoice (tenant_id, invoice_id, line_no)`; `ix_saas_invoice_line_property (tenant_id, source_property_id)`; `ix_saas_invoice_line_usage (tenant_id, usage_summary_id)`.
**Relationships:** N:1 invoice, optional tax rule/property/module/usage summary; 1:N applied usage adjustments.
**Business rules:** All prices, quantities, descriptions and tax rates are snapshotted; later plan, property-fee, module-fee, usage-rate or tax-rule changes never rewrite an issued line. Line sums must match the invoice subtotal and tax totals on write. A usage summary can be billed once as a base usage line; adjustments create separate `usage_adjustment` lines.

---

## 9. `billing.saas_payment`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_number` | `varchar(60)` | Yes | Unique within tenant |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `method` | `varchar(30)` | Yes | `card`, `bank_transfer`, `direct_debit`, `manual`, `other` |
| `provider` | `varchar(40)` | Yes | `internal`, `processor`, `manual` |
| `provider_reference` | `varchar(160)` | No | Processor payment/reference id |
| `paid_at` | `timestamptz` | No | — |
| `status` | `varchar(20)` | Yes | `pending`, `succeeded`, `failed`, `refunded`, `reconciled` |
| `failure_reason` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_saas_payment_number (tenant_id, payment_number)`; `uq_saas_payment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_saas_payment_provider_reference (tenant_id, provider, provider_reference) WHERE provider_reference IS NOT NULL`; `ck_saas_payment_amount (amount > 0)`; `ck_saas_payment_settled (status NOT IN ('succeeded','reconciled','refunded') OR paid_at IS NOT NULL)`; `ck_saas_payment_failure (status <> 'failed' OR failure_reason IS NOT NULL)`; `ck_saas_payment_status`.
**Indexes:** primary key; `ix_saas_payment_tenant_status (tenant_id, status, paid_at DESC)`; `ix_saas_payment_provider (tenant_id, provider, provider_reference)`.
**Relationships:** N:1 tenant; 1:N payment allocations.
**Business rules:** This is a SaaS subscription payment in the separate SaaS ledger; it never references `finance.payment`, a guest folio or a hotel journal. Processor requests and verified webhook callbacks flow through module N; duplicate callbacks are idempotent by provider reference. A refund sets the original payment status to `refunded` and creates a separate credit invoice line; the original payment row is never edited.

---

## 10. `billing.saas_payment_allocation`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_id` | `uuid` | Yes | FK → `billing.saas_payment.id` |
| `invoice_id` | `uuid` | Yes | FK → `billing.saas_invoice.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `allocated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, payment_id) → billing.saas_payment(tenant_id, id)`; `(tenant_id, invoice_id) → billing.saas_invoice(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_payment_allocation (tenant_id, payment_id, invoice_id)`; `uq_saas_payment_allocation_tenant_id (tenant_id, id)` for composite FKs; `ck_saas_payment_allocation_amount (amount > 0)`.
**Indexes:** primary key; `ix_payment_allocation_payment (tenant_id, payment_id)`; `ix_payment_allocation_invoice (tenant_id, invoice_id)`.
**Relationships:** N:1 payment, N:1 SaaS invoice.
**Business rules:** One payment may settle many invoices; an invoice may receive many payments. Application invariants: total allocations per payment must not exceed `billing.saas_payment.amount`, and total allocations per invoice must not exceed its balance. Allocations are append-only; a reversal creates a compensating allocation reference in a new corrective payment, never a delete. Closed billing periods reject new allocations.

---

## 11. Review checklist for C14

- [x] Covers BR-SAS-01: base subscription, per-property fees, module fees and usage charges are all represented as SaaS invoice lines.
- [x] Covers BR-SAS-02: no FK to `guests.folio`, `finance.journal_entry`, `finance.payment`, `finance.tax_code` or any hotel operational table; SaaS billing is a separate ledger.
- [x] Covers BR-SAS-03: invoices snapshot the subscription and module state; subscription changes remain in DB-01.
- [x] Covers BR-SAS-04: property-fee lines and tenant/property usage buckets are explicit.
- [x] Covers BR-SAS-05 and R-14: one append-only `usage_record` per billable outbox event, deduplicated by `event_id`, aggregated monthly by tenant, property and metric.
- [x] Tenant-aware FKs to `tenancy.subscription` and `property.property` are supported by DB-01 and DB-02 composite keys.
- [x] Global references to `platform.usage_metric` and `platform.module` are explicit; no tenant column is added to global catalogues.
- [x] R-07 applied: single tenant currency, no per-row currency column and no FX tables or provider.
- [x] R-08 applied: 12 calendar-month billing periods; no custom fiscal year and no period 13.
- [x] R-09 applied: generic tenant-defined SaaS tax rules, snapshots on lines, no seeded jurisdiction or hardcoded rate.
- [x] Usage records, finalized summaries and issued invoices are immutable; corrections use append-only adjustments and credit lines.
- [x] Payment callbacks are idempotent by provider reference; the schema stores no gateway credentials and calls no external metering service.
- [x] All mutations are written to `audit` by the owning module; notifications are emitted as internal events for module N.
- [x] Reports and SaaS dashboards remain derived read models; no operational report table is created (R-18 proposed).
- [ ] Entity names approved before C14 ERD is drawn.
- [x] `event_id` references `integrations.outbox_event(tenant_id, event_id)` through a tenant-aware composite FK.
