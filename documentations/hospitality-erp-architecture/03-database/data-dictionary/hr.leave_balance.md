# `hr.leave_balance`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `leave_type_id` | `uuid` | Yes | FK → `hr.leave_type.id` |
| `year` | `integer` | Yes | Calendar year per R-08 |
| `opening_days` | `numeric(8,2)` | Yes | Default `0` |
| `accrued_days` | `numeric(8,2)` | Yes | Default `0` |
| `used_days` | `numeric(8,2)` | Yes | Default `0` |
| `closing_days` | `numeric(8,2)` | Yes | `opening_days + accrued_days - used_days` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, leave_type_id) → hr.leave_type(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_leave_balance (tenant_id, employee_id, leave_type_id, year)`; `uq_leave_balance_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_balance_days (opening_days >= 0 AND accrued_days >= 0 AND used_days >= 0 AND closing_days >= 0 AND closing_days = opening_days + accrued_days - used_days)`.
**Indexes:** primary key; `ix_leave_balance_employee (tenant_id, employee_id, year)`; `ix_leave_balance_type (tenant_id, leave_type_id, year)`.
**Relationships:** N:1 employee/leave type; 1:N leave transactions.
**Business rules:** `year` is the fixed calendar year (R-08), not a custom fiscal period. The balance row is a maintained snapshot of append-only `hr.leave_transaction` rows; no request writes it directly. A negative closing balance is rejected.
