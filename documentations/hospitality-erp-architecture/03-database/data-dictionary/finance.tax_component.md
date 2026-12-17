# `finance.tax_component`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `tax_rule_id` | `uuid` | Yes | Parent rule |
| `component_tax_code_id` | `uuid` | Yes | FK → `finance.tax_code.id` |
| `calculation_order` | `integer` | Yes | — |
| `base_includes_prior_components` | `boolean` | Yes | Default `false` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, tax_rule_id) → finance.tax_rule(tenant_id, id)`; `(tenant_id, component_tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_tax_component (tenant_id, tax_rule_id, calculation_order)`; `ck_tax_component_order (calculation_order > 0)`.
**Indexes:** primary key; `ix_tax_component_rule (tenant_id, tax_rule_id, calculation_order)`; `ix_tax_component_code (tenant_id, component_tax_code_id)`.
**Relationships:** N:1 parent tax rule; N:1 component tax code.
**Business rules:** Implements compound-tax configuration from R-09. Application logic resolves components in `calculation_order` and snapshots each result on the transaction line. No component is hardcoded.
