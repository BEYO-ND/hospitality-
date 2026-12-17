# `hr.employee_assignment`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `position_id` | `uuid` | No | FK → `hr.position.id` |
| `cost_center_id` | `uuid` | No | FK → `finance.cost_center.id` (DB-11) |
| `assignment_type` | `varchar(20)` | Yes | `primary`, `secondary`, `temporary` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, position_id) → hr.position(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_employee_assignment (tenant_id, employee_id, property_id, COALESCE(department_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(position_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `uq_employee_assignment_tenant_id (tenant_id, id)` for composite FKs; `ck_assignment_dates (effective_to IS NULL OR effective_to >= effective_from)`; partial unique `uq_employee_primary_assignment (tenant_id, employee_id) WHERE assignment_type = 'primary' AND status = 'active'`; `ck_assignment_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_assignment_employee (tenant_id, employee_id, effective_from DESC)`; `ix_assignment_property (tenant_id, property_id, effective_from)`; `ix_assignment_cost_center (tenant_id, cost_center_id)`.
**Relationships:** N:1 employee, property, optional department/position/cost centre; referenced by payroll lines as a snapshot source.
**Business rules:** Implements the A03 HR→Finance flow of employee and cost-centre data. Assignments are effective-dated; changes append a new row instead of editing an active one. A department-specific cost centre cannot reference another property. The cost centre used in payroll is snapshotted on `hr.payroll_run_line`, not re-read later.
