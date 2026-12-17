# `hr.employee`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | No | Primary work property; null for tenant-wide staff |
| `department_id` | `uuid` | No | Primary department within that property |
| `employee_number` | `varchar(60)` | Yes | Unique within tenant |
| `first_name` | `varchar(120)` | Yes | — |
| `last_name` | `varchar(120)` | Yes | — |
| `display_name` | `varchar(200)` | Yes | — |
| `work_email` | `varchar(255)` | No | Directory value only; not a login identifier |
| `hire_date` | `date` | Yes | — |
| `termination_date` | `date` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `on_leave`, `suspended`, `terminated` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_employee_number (tenant_id, employee_number)`; `uq_employee_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_employee_work_email (tenant_id, work_email) WHERE work_email IS NOT NULL`; `ck_employee_dates (termination_date IS NULL OR termination_date >= hire_date)`; `ck_employee_termination (status = 'terminated' OR termination_date IS NULL)`; `ck_employee_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_employee_property (tenant_id, property_id)`; `ix_employee_number (tenant_id, employee_number)`; `ix_employee_status (tenant_id, status)`.
**Relationships:** N:1 optional property/department; 1:N contracts, assignments, shift assignments, attendance, leave and payroll lines.
**Business rules:** This is the HR person/master record, not a security principal. No credential, tenant membership or role is created from it; module C owns access. `created_by` is the global user who created the row per R-10. Historical employment data is preserved through effective-dated child tables rather than in-place rewrites.
