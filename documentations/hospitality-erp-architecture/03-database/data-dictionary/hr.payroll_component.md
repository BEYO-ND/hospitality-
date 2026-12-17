# `hr.payroll_component`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | e.g. `base_salary`, `overtime`, `tax_deduction` |
| `component_type` | `varchar(20)` | Yes | `earning`, `deduction`, `employer` |
| `calculation_type` | `varchar(30)` | Yes | `fixed`, `hourly_rate`, `percentage_of_base` |
| `is_taxable` | `boolean` | Yes | Default `true` for earnings |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_payroll_component_code (tenant_id, code)`; `uq_payroll_component_tenant_id (tenant_id, id)` for composite FKs; `ck_payroll_component_type`; `ck_payroll_calculation_type`; `ck_payroll_component_status`.
**Indexes:** primary key; `ix_payroll_component_code (tenant_id, code)`.
**Relationships:** 1:N employee compensation overrides, payroll line details.
**Business rules:** Tenant-defined payroll building blocks. No jurisdiction-specific tax, social-security or benefit rule is seeded; any such rule must be configured as tenant data. Finance maps component codes to accounts in its own posting configuration; HR does not write journal tables.
