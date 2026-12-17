# `billing.saas_invoice_line`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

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

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, invoice_id) → billing.saas_invoice(tenant_id, id)`; `(tenant_id, tax_rule_id) → billing.saas_tax_rule(tenant_id, id)`; `(tenant_id, source_property_id) → property.property(tenant_id, id)`; `source_module_id → platform.module(id)`; `(tenant_id, usage_summary_id) → billing.usage_summary(tenant_id, id)`.
**Constraints:** `uq_saas_invoice_line_tenant_id (tenant_id, id)` for composite FKs; `uq_saas_invoice_line (tenant_id, invoice_id, line_no)`; partial unique `uq_invoice_usage_summary (tenant_id, usage_summary_id) WHERE line_type = 'usage'`; `ck_saas_invoice_line_type`; `ck_saas_invoice_line_totals (quantity >= 0 AND unit_rate >= 0 AND tax_rate >= 0 AND tax_amount >= 0)`; `ck_saas_invoice_line_service_dates (service_end_date IS NULL OR service_start_date IS NULL OR service_end_date >= service_start_date)`; application-enforced invariant: `amount = quantity * unit_rate` except for `credit` and `usage_adjustment` lines, and line sources match `line_type` (`base` has no source, `property_fee` requires `source_property_id`, `module_fee` requires `source_module_id`, `usage`/`usage_adjustment` requires `usage_summary_id`).
**Indexes:** primary key; `ix_saas_invoice_line_invoice (tenant_id, invoice_id, line_no)`; `ix_saas_invoice_line_property (tenant_id, source_property_id)`; `ix_saas_invoice_line_usage (tenant_id, usage_summary_id)`.
**Relationships:** N:1 invoice, optional tax rule/property/module/usage summary; 1:N applied usage adjustments.
**Business rules:** All prices, quantities, descriptions and tax rates are snapshotted; later plan, property-fee, module-fee, usage-rate or tax-rule changes never rewrite an issued line. Line sums must match the invoice subtotal and tax totals on write. A usage summary can be billed once as a base usage line; adjustments create separate `usage_adjustment` lines.
