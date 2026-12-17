# `hr.employment_contract`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `contract_number` | `varchar(60)` | Yes | Unique within employee |
| `position_id` | `uuid` | No | FK → `hr.position.id` |
| `contract_type` | `varchar(30)` | Yes | `full_time`, `part_time`, `casual`, `seasonal`, `other` |
| `start_date` | `date` | Yes | — |
| `end_date` | `date` | No | Null = open-ended |
| `work_hours_per_week` | `numeric(8,2)` | No | — |
| `base_salary_amount` | `numeric(18,4)` | Yes | Tenant currency; may be `0` for hourly staff |
| `pay_frequency` | `varchar(20)` | Yes | `weekly`, `biweekly`, `monthly` |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `expired`, `terminated` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, position_id) → hr.position(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_employment_contract_number (tenant_id, employee_id, contract_number)`; `uq_employment_contract_tenant_id (tenant_id, id)` for composite FKs; `ck_contract_dates (end_date IS NULL OR end_date >= start_date)`; `ck_contract_amounts (base_salary_amount >= 0 AND (work_hours_per_week IS NULL OR work_hours_per_week >= 0))`; partial unique `uq_employee_active_contract (tenant_id, employee_id) WHERE status = 'active'`; `ck_contract_status`.
**Indexes:** primary key; `ix_contract_employee (tenant_id, employee_id, start_date DESC)`; `ix_contract_position (tenant_id, position_id)`.
**Relationships:** N:1 employee; N:1 optional position; 1:N compensation overrides.
**Business rules:** Contracts are effective-dated and never edited in place once active; a replacement contract supersedes the prior one. Only one active contract per employee is allowed. Amounts are always in the tenant currency (R-07).
