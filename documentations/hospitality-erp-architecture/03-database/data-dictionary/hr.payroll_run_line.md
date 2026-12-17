# `hr.payroll_run_line`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | No | FK → `property.property.id` |
| `payroll_run_id` | `uuid` | Yes | FK → `hr.payroll_run.id` |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `cost_center_id` | `uuid` | No | FK → `finance.cost_center.id`; snapshot from assignment |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `gross_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `deductions_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `net_amount` | `numeric(18,4)` | Yes | `gross_amount - deductions_amount` |
| `status` | `varchar(20)` | Yes | `calculated`, `approved`, `posted` |
| `journal_line_id` | `uuid` | No | FK → `finance.journal_line.id`; set by Finance |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, payroll_run_id) → hr.payroll_run(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, journal_line_id) → finance.journal_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_payroll_run_line (tenant_id, payroll_run_id, employee_id)`; `uq_payroll_run_line_tenant_id (tenant_id, id)` for composite FKs; `ck_payroll_line_amounts (gross_amount >= 0 AND deductions_amount >= 0 AND net_amount >= 0 AND net_amount = gross_amount - deductions_amount)`; `ck_payroll_line_post (status <> 'posted' OR journal_line_id IS NOT NULL)`; `ck_payroll_line_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_payroll_line_run (tenant_id, payroll_run_id)`; `ix_payroll_line_employee (tenant_id, employee_id, created_at DESC)`; `ix_payroll_line_cost_center (tenant_id, cost_center_id)`.
**Relationships:** N:1 run, employee, optional property/department/cost centre/journal line; 1:N component details.
**Business rules:** One line per employee per run. Cost centre and department are snapshotted from the active assignment at calculation time; later assignment changes do not rewrite a posted run. Implements the A03 employee/cost-centre interface to Finance. No journal line is written by HR.
