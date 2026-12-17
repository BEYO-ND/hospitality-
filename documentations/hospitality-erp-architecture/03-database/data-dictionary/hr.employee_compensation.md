# `hr.employee_compensation`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `payroll_component_id` | `uuid` | Yes | FK → `hr.payroll_component.id` |
| `amount` | `numeric(18,4)` | No | Fixed amount in tenant currency |
| `percentage` | `numeric(9,6)` | No | Fraction of base salary |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, payroll_component_id) → hr.payroll_component(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_employee_compensation (tenant_id, employee_id, payroll_component_id, effective_from)`; `uq_employee_compensation_tenant_id (tenant_id, id)` for composite FKs; `ck_compensation_value ((amount IS NOT NULL AND percentage IS NULL) OR (amount IS NULL AND percentage IS NOT NULL))`; `ck_compensation_amount (amount IS NULL OR amount >= 0)`; `ck_compensation_percentage (percentage IS NULL OR percentage >= 0)`; `ck_compensation_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_employee_compensation_status`.
**Indexes:** primary key; `ix_employee_compensation_employee (tenant_id, employee_id, effective_from DESC)`; `ix_employee_compensation_component (tenant_id, payroll_component_id)`.
**Relationships:** N:1 employee; N:1 payroll component.
**Business rules:** Base salary lives on the active `hr.employment_contract`; this table holds effective-dated allowances and recurring deductions. Rows are append-only; a change closes the prior row and adds a new one. Single tenant currency applies (R-07).
