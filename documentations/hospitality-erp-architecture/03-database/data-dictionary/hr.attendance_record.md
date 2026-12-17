# `hr.attendance_record`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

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

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, property_id, shift_id) → hr.shift(tenant_id, property_id, id)`; `(tenant_id, replaced_by_id) → hr.attendance_record(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_attendance (tenant_id, employee_id, work_date, COALESCE(shift_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `uq_attendance_tenant_id (tenant_id, id)` for composite FKs; `ck_attendance_times (clock_out_at IS NULL OR clock_in_at IS NULL OR clock_out_at >= clock_in_at)`; `ck_attendance_hours (hours_worked >= 0 AND overtime_hours >= 0 AND break_minutes >= 0)`; `ck_attendance_no_self_replace (replaced_by_id <> id)`; `ck_attendance_status`. Application-enforced invariant: `status = 'completed'` requires both clock times.
**Indexes:** primary key; `ix_attendance_employee (tenant_id, employee_id, work_date DESC)`; `ix_attendance_property (tenant_id, property_id, work_date)`; `ix_attendance_shift (tenant_id, shift_id, work_date)`.
**Relationships:** N:1 employee, property, optional shift; self-referencing correction chain.
**Business rules:** Hours are computed from clock times and break minutes when the row is completed; a completed row is never edited. Corrections append a new row and set the old row to `replaced` with `replaced_by_id`. No QR/RFID scan is used. Payroll reads completed, non-replaced attendance through an approved interface.
