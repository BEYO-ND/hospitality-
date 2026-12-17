# `hr.leave_request`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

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

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, leave_type_id) → hr.leave_type(tenant_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `requested_by`, `approved_by → identity.user(id)`.
**Constraints:** `uq_leave_request_number (tenant_id, request_number)`; `uq_leave_request_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_request_dates (end_date >= start_date AND days_requested > 0)`; `ck_leave_request_approval (status IN ('approved','rejected','taken') OR (approved_by IS NULL AND approved_at IS NULL))`; `ck_leave_request_reject (status <> 'rejected' OR rejection_reason IS NOT NULL)`; `ck_leave_request_status`; partial GiST exclusion `ex_leave_no_overlap` on `(tenant_id, employee_id, daterange(start_date, end_date + 1, '[)') WITH &&) WHERE status IN ('approved','taken')` (requires `btree_gist`).
**Indexes:** primary key; `ix_leave_request_employee (tenant_id, employee_id, start_date DESC)`; `ix_leave_request_type (tenant_id, leave_type_id, status)`; `ix_leave_request_approval (tenant_id, approval_id)`.
**Relationships:** N:1 employee/leave type; N:1 optional generic approval; 1:N leave transactions.
**Business rules:** `approval_id` is used only when the leave type requires the generic sensitive-action gate; routine leave approval is recorded by `approved_by`/`approved_at`. Approved leave does not edit the balance directly; it emits an approved interface that appends `hr.leave_transaction`. Overlapping approved ranges for the same employee are rejected.
