# `billing.saas_tax_rule`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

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

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_saas_tax_rule (tenant_id, code, effective_from)`; `uq_saas_tax_rule_tenant_id (tenant_id, id)` for composite FKs; `ck_saas_tax_rate (rate >= 0)`; `ck_saas_tax_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_saas_tax_rule_status`.
**Indexes:** primary key; `ix_saas_tax_rule_code (tenant_id, code, effective_from DESC)`.
**Relationships:** 1:N SaaS invoice lines.
**Business rules:** Generic SaaS-only tax configuration with no country or jurisdiction seed and no hardcoded rate (R-09). This is not the hotel tax framework in `finance`; no finance tax code is referenced because SaaS billing uses a separate ledger (BR-SAS-02). Invoice lines snapshot the applied rate.
