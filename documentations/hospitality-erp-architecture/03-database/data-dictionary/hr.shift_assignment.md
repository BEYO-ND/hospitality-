# `hr.shift_assignment`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `shift_id` | `uuid` | Yes | FK → `hr.shift.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `recurrence_rule` | `varchar(80)` | Yes | `none`, `daily`, `weekly`, `specific_dates` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, property_id, shift_id) → hr.shift(tenant_id, property_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_shift_assignment (tenant_id, employee_id, shift_id, effective_from)`; `uq_shift_assignment_tenant_id (tenant_id, id)` for composite FKs; `ck_shift_assignment_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_recurrence_rule`; `ck_shift_assignment_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_shift_assignment_employee (tenant_id, employee_id, effective_from DESC)`; `ix_shift_assignment_shift (tenant_id, property_id, shift_id)`.
**Relationships:** N:1 employee, property, shift, optional department.
**Business rules:** Assignments are effective-dated and append-only. `specific_dates` uses a separate schedule in module K or manual attendance rows; no external calendar platform is integrated.
