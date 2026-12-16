# Logical Model — Human Resources (C12)

**Document ID:** DB-12
**Status:** Logical model for review. ERD C12 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This schema owns employees, contracts, positions, assignments, shifts, attendance, leave and payroll calculation plus employee-expense claims. Module C owns global users, credentials and tenant memberships; no employee-to-user or employee-to-membership link is silently introduced here. Finance alone writes journals and executes payments; HR sends employee and cost-centre data through approved interfaces and stores only returned Finance references. R-07 fixes one currency per tenant with no FX. R-08 fixes the fixed calendar year with 12 monthly periods, used by leave balances and payroll runs. No jurisdiction-specific payroll rules are seeded; components and leave types are tenant-defined configuration. No QR/RFID, external payroll provider, bank feed or payment gateway is modelled. P&L and HR reports are derived read models (R-18 remains proposed).

---

## 1. `hr.employee`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_employee_number (tenant_id, employee_number)`; `uq_employee_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_employee_work_email (tenant_id, work_email) WHERE work_email IS NOT NULL`; `ck_employee_dates (termination_date IS NULL OR termination_date >= hire_date)`; `ck_employee_termination (status = 'terminated' OR termination_date IS NULL)`; `ck_employee_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_employee_property (tenant_id, property_id)`; `ix_employee_number (tenant_id, employee_number)`; `ix_employee_status (tenant_id, status)`.
**Relationships:** N:1 optional property/department; 1:N contracts, assignments, shift assignments, attendance, leave and payroll lines.
**Business rules:** This is the HR person/master record, not a security principal. No credential, tenant membership or role is created from it; module C owns access. `created_by` is the global user who created the row per R-10. Historical employment data is preserved through effective-dated child tables rather than in-place rewrites.

---

## 2. `hr.position`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | e.g. `front_desk_agent`, `chef_de_partie` |
| `grade` | `varchar(60)` | No | Tenant-defined job grade |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_position_code (tenant_id, code)`; `uq_position_tenant_id (tenant_id, id)` for composite FKs; `ck_position_status`.
**Indexes:** primary key; `ix_position_code (tenant_id, code)`.
**Relationships:** 1:N contracts and assignments.
**Business rules:** Tenant-defined job catalogue. No country-specific job classification is seeded.

---

## 3. `hr.employment_contract`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, position_id) → hr.position(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_employment_contract_number (tenant_id, employee_id, contract_number)`; `uq_employment_contract_tenant_id (tenant_id, id)` for composite FKs; `ck_contract_dates (end_date IS NULL OR end_date >= start_date)`; `ck_contract_amounts (base_salary_amount >= 0 AND (work_hours_per_week IS NULL OR work_hours_per_week >= 0))`; partial unique `uq_employee_active_contract (tenant_id, employee_id) WHERE status = 'active'`; `ck_contract_status`.
**Indexes:** primary key; `ix_contract_employee (tenant_id, employee_id, start_date DESC)`; `ix_contract_position (tenant_id, position_id)`.
**Relationships:** N:1 employee; N:1 optional position; 1:N compensation overrides.
**Business rules:** Contracts are effective-dated and never edited in place once active; a replacement contract supersedes the prior one. Only one active contract per employee is allowed. Amounts are always in the tenant currency (R-07).

---

## 4. `hr.employee_assignment`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, position_id) → hr.position(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_employee_assignment (tenant_id, employee_id, property_id, COALESCE(department_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(position_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `uq_employee_assignment_tenant_id (tenant_id, id)` for composite FKs; `ck_assignment_dates (effective_to IS NULL OR effective_to >= effective_from)`; partial unique `uq_employee_primary_assignment (tenant_id, employee_id) WHERE assignment_type = 'primary' AND status = 'active'`; `ck_assignment_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_assignment_employee (tenant_id, employee_id, effective_from DESC)`; `ix_assignment_property (tenant_id, property_id, effective_from)`; `ix_assignment_cost_center (tenant_id, cost_center_id)`.
**Relationships:** N:1 employee, property, optional department/position/cost centre; referenced by payroll lines as a snapshot source.
**Business rules:** Implements the A03 HR→Finance flow of employee and cost-centre data. Assignments are effective-dated; changes append a new row instead of editing an active one. A department-specific cost centre cannot reference another property. The cost centre used in payroll is snapshotted on `hr.payroll_run_line`, not re-read later.

---

## 5. `hr.shift`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(160)` | Yes | — |
| `start_time` | `time` | Yes | — |
| `end_time` | `time` | Yes | Earlier than `start_time` means overnight |
| `break_minutes` | `integer` | Yes | Default `0` |
| `grace_minutes` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_shift_code (tenant_id, property_id, code)`; `uq_shift_tenant_id (tenant_id, id)` for composite FKs; `uq_shift_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_shift_time (start_time <> end_time)`; `ck_shift_minutes (break_minutes >= 0 AND grace_minutes >= 0)`; `ck_shift_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_shift_property (tenant_id, property_id)`; `ix_shift_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property/department; 1:N shift assignments and attendance records.
**Business rules:** Shift definitions are property-owned templates. No QR/RFID tag is stored; attendance is recorded by explicit date/time rows.

---

## 6. `hr.shift_assignment`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, property_id, shift_id) → hr.shift(tenant_id, property_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_shift_assignment (tenant_id, employee_id, shift_id, effective_from)`; `uq_shift_assignment_tenant_id (tenant_id, id)` for composite FKs; `ck_shift_assignment_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_recurrence_rule`; `ck_shift_assignment_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_shift_assignment_employee (tenant_id, employee_id, effective_from DESC)`; `ix_shift_assignment_shift (tenant_id, property_id, shift_id)`.
**Relationships:** N:1 employee, property, shift, optional department.
**Business rules:** Assignments are effective-dated and append-only. `specific_dates` uses a separate schedule in module K or manual attendance rows; no external calendar platform is integrated.

---

## 7. `hr.attendance_record`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `shift_id` | `uuid` | No | FK → `hr.shift.id` |
| `work_date` | `date` | Yes | — |
| `clock_in_at` | `timestamptz` | No | — |
| `clock_out_at` | `timestamptz` | No | — |
| `break_minutes` | `numeric(8,2)` | Yes | Default `0` |
| `hours_worked` | `numeric(8,2)` | Yes | Derived at write time |
| `overtime_hours` | `numeric(8,2)` | Yes | Default `0` |
| `source` | `varchar(20)` | Yes | `manual`, `terminal`, `import` |
| `status` | `varchar(20)` | Yes | `open`, `completed`, `corrected`, `replaced` |
| `replaced_by_id` | `uuid` | No | Self FK to the correcting record |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, property_id, shift_id) → hr.shift(tenant_id, property_id, id)`; `(tenant_id, replaced_by_id) → hr.attendance_record(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_attendance (tenant_id, employee_id, work_date, COALESCE(shift_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `uq_attendance_tenant_id (tenant_id, id)` for composite FKs; `ck_attendance_times (clock_out_at IS NULL OR clock_in_at IS NULL OR clock_out_at >= clock_in_at)`; `ck_attendance_hours (hours_worked >= 0 AND overtime_hours >= 0 AND break_minutes >= 0)`; `ck_attendance_no_self_replace (replaced_by_id <> id)`; `ck_attendance_status`. Application-enforced invariant: `status = 'completed'` requires both clock times.
**Indexes:** primary key; `ix_attendance_employee (tenant_id, employee_id, work_date DESC)`; `ix_attendance_property (tenant_id, property_id, work_date)`; `ix_attendance_shift (tenant_id, shift_id, work_date)`.
**Relationships:** N:1 employee, property, optional shift; self-referencing correction chain.
**Business rules:** Hours are computed from clock times and break minutes when the row is completed; a completed row is never edited. Corrections append a new row and set the old row to `replaced` with `replaced_by_id`. No QR/RFID scan is used. Payroll reads completed, non-replaced attendance through an approved interface.

---

## 8. `hr.leave_type`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `is_paid` | `boolean` | Yes | Default `true` |
| `requires_approval` | `boolean` | Yes | Default `true` |
| `accrual_rule` | `varchar(30)` | Yes | `none`, `monthly`, `annual`, `manual` |
| `default_entitlement_days` | `numeric(8,2)` | Yes | Default `0` |
| `carry_over_allowed` | `boolean` | Yes | Default `false` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_leave_type_code (tenant_id, code)`; `uq_leave_type_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_entitlement (default_entitlement_days >= 0)`; `ck_leave_accrual_rule`; `ck_leave_type_status`.
**Indexes:** primary key; `ix_leave_type_code (tenant_id, code)`.
**Relationships:** 1:N balances, requests and transactions.
**Business rules:** Tenant-defined leave catalogue. No jurisdiction-specific entitlement or holiday calendar is seeded.

---

## 9. `hr.leave_balance`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, leave_type_id) → hr.leave_type(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_leave_balance (tenant_id, employee_id, leave_type_id, year)`; `uq_leave_balance_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_balance_days (opening_days >= 0 AND accrued_days >= 0 AND used_days >= 0 AND closing_days >= 0 AND closing_days = opening_days + accrued_days - used_days)`.
**Indexes:** primary key; `ix_leave_balance_employee (tenant_id, employee_id, year)`; `ix_leave_balance_type (tenant_id, leave_type_id, year)`.
**Relationships:** N:1 employee/leave type; 1:N leave transactions.
**Business rules:** `year` is the fixed calendar year (R-08), not a custom fiscal period. The balance row is a maintained snapshot of append-only `hr.leave_transaction` rows; no request writes it directly. A negative closing balance is rejected.

---

## 10. `hr.leave_request`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `leave_type_id` | `uuid` | Yes | FK → `hr.leave_type.id` |
| `request_number` | `varchar(60)` | Yes | Unique within tenant |
| `start_date` | `date` | Yes | — |
| `end_date` | `date` | Yes | Inclusive |
| `days_requested` | `numeric(8,2)` | Yes | — |
| `reason` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `submitted`, `approved`, `rejected`, `taken`, `cancelled` |
| `approval_id` | `uuid` | No | FK → `identity.sensitive_action_approval.id` |
| `requested_by` | `uuid` | Yes | FK → `identity.user.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `approved_at` | `timestamptz` | No | — |
| `rejection_reason` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, leave_type_id) → hr.leave_type(tenant_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `requested_by`, `approved_by → identity.user(id)`.
**Constraints:** `uq_leave_request_number (tenant_id, request_number)`; `uq_leave_request_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_request_dates (end_date >= start_date AND days_requested > 0)`; `ck_leave_request_approval (status IN ('approved','rejected','taken') OR (approved_by IS NULL AND approved_at IS NULL))`; `ck_leave_request_reject (status <> 'rejected' OR rejection_reason IS NOT NULL)`; `ck_leave_request_status`; partial GiST exclusion `ex_leave_no_overlap` on `(tenant_id, employee_id, daterange(start_date, end_date + 1, '[)') WITH &&) WHERE status IN ('approved','taken')` (requires `btree_gist`).
**Indexes:** primary key; `ix_leave_request_employee (tenant_id, employee_id, start_date DESC)`; `ix_leave_request_type (tenant_id, leave_type_id, status)`; `ix_leave_request_approval (tenant_id, approval_id)`.
**Relationships:** N:1 employee/leave type; N:1 optional generic approval; 1:N leave transactions.
**Business rules:** `approval_id` is used only when the leave type requires the generic sensitive-action gate; routine leave approval is recorded by `approved_by`/`approved_at`. Approved leave does not edit the balance directly; it emits an approved interface that appends `hr.leave_transaction`. Overlapping approved ranges for the same employee are rejected.

---

## 11. `hr.leave_transaction`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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

**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, leave_type_id) → hr.leave_type(tenant_id, id)`; `(tenant_id, leave_request_id) → hr.leave_request(tenant_id, id)`; `(tenant_id, leave_balance_id) → hr.leave_balance(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_leave_transaction_days (days <> 0)`; `ck_leave_transaction_type`; `uq_leave_transaction_reference (tenant_id, reference, transaction_type, days) WHERE reference IS NOT NULL`.
**Indexes:** primary key; `ix_leave_transaction_balance (tenant_id, leave_balance_id, transaction_date DESC)`; `ix_leave_transaction_employee (tenant_id, employee_id, year)`; `ix_leave_transaction_request (tenant_id, leave_request_id)`.
**Relationships:** N:1 employee, leave type, optional request, balance.
**Business rules:** Append-only and immutable. `hr.leave_balance` is derived from these rows. A reversal is a new row and never deletes or edits the original. Idempotency for scheduled accrual jobs is enforced through `reference` plus the partial unique index.

---

## 12. `hr.payroll_component`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_payroll_component_code (tenant_id, code)`; `uq_payroll_component_tenant_id (tenant_id, id)` for composite FKs; `ck_payroll_component_type`; `ck_payroll_calculation_type`; `ck_payroll_component_status`.
**Indexes:** primary key; `ix_payroll_component_code (tenant_id, code)`.
**Relationships:** 1:N employee compensation overrides, payroll line details.
**Business rules:** Tenant-defined payroll building blocks. No jurisdiction-specific tax, social-security or benefit rule is seeded; any such rule must be configured as tenant data. Finance maps component codes to accounts in its own posting configuration; HR does not write journal tables.

---

## 13. `hr.employee_compensation`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, payroll_component_id) → hr.payroll_component(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_employee_compensation (tenant_id, employee_id, payroll_component_id, effective_from)`; `uq_employee_compensation_tenant_id (tenant_id, id)` for composite FKs; `ck_compensation_value ((amount IS NOT NULL AND percentage IS NULL) OR (amount IS NULL AND percentage IS NOT NULL))`; `ck_compensation_amount (amount IS NULL OR amount >= 0)`; `ck_compensation_percentage (percentage IS NULL OR percentage >= 0)`; `ck_compensation_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_employee_compensation_status`.
**Indexes:** primary key; `ix_employee_compensation_employee (tenant_id, employee_id, effective_from DESC)`; `ix_employee_compensation_component (tenant_id, payroll_component_id)`.
**Relationships:** N:1 employee; N:1 payroll component.
**Business rules:** Base salary lives on the active `hr.employment_contract`; this table holds effective-dated allowances and recurring deductions. Rows are append-only; a change closes the prior row and adds a new one. Single tenant currency applies (R-07).

---

## 14. `hr.payroll_run`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `run_number` | `varchar(60)` | Yes | Unique within legal entity |
| `run_type` | `varchar(20)` | Yes | `regular`, `bonus`, `off_cycle` |
| `period_start` | `date` | Yes | — |
| `period_end` | `date` | Yes | — |
| `total_gross` | `numeric(18,4)` | Yes | Tenant currency |
| `total_deductions` | `numeric(18,4)` | Yes | Tenant currency |
| `total_net` | `numeric(18,4)` | Yes | `total_gross - total_deductions` |
| `status` | `varchar(20)` | Yes | `draft`, `calculated`, `approved`, `posted`, `cancelled` |
| `calculated_at` | `timestamptz` | No | — |
| `approval_id` | `uuid` | No | FK → `identity.sensitive_action_approval.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `approved_at` | `timestamptz` | No | — |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id`; set by Finance |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, accounting_book_id, financial_period_id) → finance.financial_period(tenant_id, accounting_book_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `approved_by`, `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_payroll_run_number (tenant_id, legal_entity_id, run_number)`; `uq_payroll_run_tenant_id (tenant_id, id)` for composite FKs; `uq_payroll_run_scope_id (tenant_id, accounting_book_id, id)`; `ck_payroll_run_dates (period_start <= period_end)`; `ck_payroll_run_amounts (total_gross >= 0 AND total_deductions >= 0 AND total_net >= 0 AND total_net = total_gross - total_deductions)`; `ck_payroll_run_post (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_payroll_run_status`. Application-enforced invariant: `period_start` and `period_end` fall inside the selected `finance.financial_period`.
**Indexes:** primary key; `ix_payroll_run_entity (tenant_id, legal_entity_id, period_start DESC)`; `ix_payroll_run_period (tenant_id, financial_period_id)`; `ix_payroll_run_status (tenant_id, status, period_start DESC)`.
**Relationships:** N:1 legal entity, accounting book, financial period, optional approval/journal; 1:N lines.
**Business rules:** HR calculates and approves a run; Finance posts the approved interface and returns `journal_entry_id`. R-08 applies: a run maps to one fixed calendar month. A posted run is immutable; corrections use a new off-cycle run. No external payroll provider or bank file is generated in v1.

---

## 15. `hr.payroll_run_line`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, payroll_run_id) → hr.payroll_run(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, journal_line_id) → finance.journal_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_payroll_run_line (tenant_id, payroll_run_id, employee_id)`; `uq_payroll_run_line_tenant_id (tenant_id, id)` for composite FKs; `ck_payroll_line_amounts (gross_amount >= 0 AND deductions_amount >= 0 AND net_amount >= 0 AND net_amount = gross_amount - deductions_amount)`; `ck_payroll_line_post (status <> 'posted' OR journal_line_id IS NOT NULL)`; `ck_payroll_line_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_payroll_line_run (tenant_id, payroll_run_id)`; `ix_payroll_line_employee (tenant_id, employee_id, created_at DESC)`; `ix_payroll_line_cost_center (tenant_id, cost_center_id)`.
**Relationships:** N:1 run, employee, optional property/department/cost centre/journal line; 1:N component details.
**Business rules:** One line per employee per run. Cost centre and department are snapshotted from the active assignment at calculation time; later assignment changes do not rewrite a posted run. Implements the A03 employee/cost-centre interface to Finance. No journal line is written by HR.

---

## 16. `hr.payroll_line_detail`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payroll_run_line_id` | `uuid` | Yes | FK → `hr.payroll_run_line.id` |
| `payroll_component_id` | `uuid` | Yes | FK → `hr.payroll_component.id` |
| `quantity` | `numeric(12,4)` | No | Hours or units where applicable |
| `rate` | `numeric(18,4)` | No | Snapshot, tenant currency |
| `amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `is_taxable_snapshot` | `boolean` | Yes | Snapshot from component |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, payroll_run_line_id) → hr.payroll_run_line(tenant_id, id)`; `(tenant_id, payroll_component_id) → hr.payroll_component(tenant_id, id)`.
**Constraints:** `uq_payroll_line_detail (tenant_id, payroll_run_line_id, payroll_component_id)`; `ck_payroll_detail_amount (amount >= 0 AND (quantity IS NULL OR quantity >= 0) AND (rate IS NULL OR rate >= 0))`.
**Indexes:** primary key; `ix_payroll_detail_line (tenant_id, payroll_run_line_id)`; `ix_payroll_detail_component (tenant_id, payroll_component_id)`.
**Relationships:** N:1 payroll run line; N:1 payroll component.
**Business rules:** Append-only breakdown of the line totals. Component type, rate and taxable flag are snapshotted so later catalogue edits cannot change a calculated or posted run. Sums must match `hr.payroll_run_line.gross_amount` and `deductions_amount` by component type, enforced by application on calculation.

---

## 17. `hr.expense_category`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `requires_receipt` | `boolean` | Yes | Default `true` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_expense_category_code (tenant_id, code)`; `uq_expense_category_tenant_id (tenant_id, id)` for composite FKs; `ck_expense_category_status`.
**Indexes:** primary key; `ix_expense_category_code (tenant_id, code)`.
**Relationships:** 1:N employee expense lines.
**Business rules:** Tenant-defined reimbursement categories. No receipt file is stored here; `receipt_reference` is an internal object-storage key owned by the document service.

---

## 18. `hr.employee_expense`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `expense_number` | `varchar(60)` | Yes | Unique within tenant |
| `submitted_at` | `timestamptz` | No | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `draft`, `submitted`, `approved`, `rejected`, `reimbursed`, `cancelled` |
| `approval_id` | `uuid` | No | FK → `identity.sensitive_action_approval.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `approved_at` | `timestamptz` | No | — |
| `payment_id` | `uuid` | No | FK → `finance.payment.id`; set by Finance |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id`; set by Finance |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `(tenant_id, payment_id) → finance.payment(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `approved_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_employee_expense_number (tenant_id, expense_number)`; `uq_expense_tenant_id (tenant_id, id)` for composite FKs; `uq_expense_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_expense_amount (total_amount >= 0)`; `ck_expense_submit (status = 'draft' OR submitted_at IS NOT NULL)`; `ck_expense_approve (status IN ('approved','reimbursed') OR (approved_by IS NULL AND approved_at IS NULL))`; `ck_expense_reimburse (status <> 'reimbursed' OR (payment_id IS NOT NULL AND journal_entry_id IS NOT NULL))`; `ck_expense_status`.
**Indexes:** primary key; `ix_expense_employee (tenant_id, employee_id, created_at DESC)`; `ix_expense_property (tenant_id, property_id, status)`; `ix_expense_payment (tenant_id, payment_id)`.
**Relationships:** N:1 property, employee, optional approval/payment/journal; 1:N lines.
**Business rules:** HR owns the claim workflow. Finance alone posts the reimbursement journal and executes the payment, then returns the references. An approved claim is immutable except for rejection before reimbursement or cancellation by a new corrective claim. No external expense or payment platform is integrated.

---

## 19. `hr.employee_expense_line`

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `expense_id` | `uuid` | Yes | FK → `hr.employee_expense.id` |
| `line_no` | `integer` | Yes | — |
| `expense_category_id` | `uuid` | Yes | FK → `hr.expense_category.id` |
| `expense_date` | `date` | Yes | — |
| `description` | `varchar(255)` | Yes | — |
| `amount` | `numeric(18,4)` | Yes | Tenant currency, exclusive of tax |
| `tax_code_id` | `uuid` | No | FK → `finance.tax_code.id` (DB-11) |
| `tax_rate` | `numeric(12,6)` | No | Snapshot, never re-read |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0`; snapshot |
| `receipt_reference` | `varchar(200)` | No | Internal object key; no QR/RFID |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, expense_id) → hr.employee_expense(tenant_id, property_id, id)`; `(tenant_id, expense_category_id) → hr.expense_category(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_expense_line (tenant_id, expense_id, line_no)`; `ck_expense_line_amount (amount >= 0 AND tax_amount >= 0)`; `ck_expense_line_tax (tax_code_id IS NULL OR tax_rate IS NOT NULL)`. Application-enforced invariant: `requires_receipt` on the category requires `receipt_reference`.
**Indexes:** primary key; `ix_expense_line_expense (tenant_id, expense_id, line_no)`; `ix_expense_line_category (tenant_id, expense_category_id)`; `ix_expense_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 expense, category, optional tax code.
**Business rules:** Tax is snapshotted using the generic DB-11 tax framework; no jurisdiction-specific rate is hardcoded (R-09). Sum of lines plus tax must match `hr.employee_expense.total_amount`, enforced on write. A line is immutable once its claim is approved.

---

## 20. Review checklist for C12

- [x] Covers every module-J scope item: employees, contracts, assignments, shifts, attendance, leave, payroll, approvals and employee expenses.
- [x] No employee-to-user or employee-to-membership link is introduced; module C owns identity and access (R-10).
- [x] `created_by`, `requested_by`, `approved_by` and `posted_by` reference global `identity.user`.
- [x] HR sends employee and cost-centre data to Finance through approved interfaces; Finance alone writes journals and executes payments (A03, A04, DB-11).
- [x] Cross-schema FKs to `organization.legal_entity`, `finance.accounting_book`, `finance.financial_period`, `finance.cost_center`, `finance.tax_code`, `finance.journal_entry`, `finance.journal_line` and `finance.payment` are tenant-aware and confirmed by DB-11.
- [x] R-07 applied: single tenant currency; no FX tables or external FX provider.
- [x] R-08 applied: leave balances use the calendar year; payroll runs map to one fixed monthly `finance.financial_period`.
- [x] Generic tenant-defined payroll components and leave types; no jurisdiction-specific rules seeded.
- [x] Contracts, assignments, compensation, shift assignments, leave balances and attendance corrections are effective-dated or append-only; posted payroll and reimbursed claims are immutable.
- [x] Generic `identity.sensitive_action_approval` is referenced for sensitive approvals; no duplicate approval engine is created.
- [x] No QR/RFID, external payroll provider, bank feed, payment gateway or third-party business integration.
- [x] P&L and HR reports remain derived read models; no operational report table is created (R-18 proposed).
- [ ] Employee-to-user/membership linkage intentionally not modelled; raise a decision if system-access linkage is required.
- [ ] Entity names approved before C12 ERD is drawn.
