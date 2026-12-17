# `finance.tax_rule`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `tax_code_id` | `uuid` | Yes | FK → `finance.tax_code.id` |
| `rate` | `numeric(12,6)` | Yes | Fraction of taxable base |
| `calculation_order` | `integer` | Yes | — |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_tax_rule (tenant_id, tax_code_id, effective_from, calculation_order)`; `uq_tax_rule_tenant_id (tenant_id, id)` for composite FKs; `ck_tax_rule_rate (rate >= 0)`; `ck_tax_rule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_tax_rule_status`.
**Indexes:** primary key; `ix_tax_rule_code (tenant_id, tax_code_id, effective_from)`; `ix_tax_rule_effective (tenant_id, effective_from, effective_to)`.
**Relationships:** N:1 tax code; 1:N compound components.
**Business rules:** Rates are tenant data and remain editable with effective dating; historical transaction snapshots are never recalculated. A rule created in C11 is used by all modules through the same tax-code reference.
