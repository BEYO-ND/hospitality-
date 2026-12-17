# `finance.tax_code`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** none beyond `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_tax_code_code (tenant_id, code)`; `uq_tax_code_tenant_id (tenant_id, id)` for composite FKs; `ck_tax_code_status`.
**Indexes:** primary key; `ix_tax_code_code (tenant_id, code)`.
**Relationships:** 1:N rules; 1:N compound components; referenced by PMS, Restaurant, Meal Packages, Procurement and Guest folios.
**Business rules:** Resolves all deferred `finance.tax_code` FKs in DB-04/05/06/07/09/10. No jurisdiction templates are seeded and no rate is implied by the code (R-09). Transaction lines snapshot the applied rate, not the current rule.
