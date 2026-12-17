# `hr.leave_transaction`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `leave_type_id` | `uuid` | Yes | FK → `hr.leave_type.id` |
| `leave_request_id` | `uuid` | No | FK → `hr.leave_request.id` |
| `leave_balance_id` | `uuid` | Yes | FK → `hr.leave_balance.id` |
| `transaction_type` | `varchar(30)` | Yes | `accrual`, `usage`, `adjustment`, `carry_over`, `reversal` |
| `days` | `numeric(8,2)` | Yes | Signed: accrual positive, usage negative |
| `transaction_date` | `date` | Yes | — |
| `year` | `integer` | Yes | Calendar year per R-08 |
| `reference` | `varchar(120)` | No | Source request or job reference |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, leave_type_id) → hr.leave_type(tenant_id, id)`; `(tenant_id, leave_request_id) → hr.leave_request(tenant_id, id)`; `(tenant_id, leave_balance_id) → hr.leave_balance(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_leave_transaction_days (days <> 0)`; `ck_leave_transaction_type`; `uq_leave_transaction_reference (tenant_id, reference, transaction_type, days) WHERE reference IS NOT NULL`.
**Indexes:** primary key; `ix_leave_transaction_balance (tenant_id, leave_balance_id, transaction_date DESC)`; `ix_leave_transaction_employee (tenant_id, employee_id, year)`; `ix_leave_transaction_request (tenant_id, leave_request_id)`.
**Relationships:** N:1 employee, leave type, optional request, balance.
**Business rules:** Append-only and immutable. `hr.leave_balance` is derived from these rows. A reversal is a new row and never deletes or edits the original. Idempotency for scheduled accrual jobs is enforced through `reference` plus the partial unique index.
