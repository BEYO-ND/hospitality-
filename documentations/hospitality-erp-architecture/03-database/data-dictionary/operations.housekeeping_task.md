# `operations.housekeeping_task`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `task_type_id` | `uuid` | Yes | FK → `operations.housekeeping_task_type.id` |
| `schedule_id` | `uuid` | No | FK → `operations.housekeeping_schedule.id` |
| `task_number` | `varchar(60)` | Yes | Unique within property |
| `source` | `varchar(30)` | Yes | `schedule`, `checkout`, `request`, `inspection_followup`, `other` |
| `source_id` | `uuid` | No | Aggregate id in the source module; not a DB FK |
| `status` | `varchar(20)` | Yes | `pending`, `assigned`, `in_progress`, `completed`, `cancelled` |
| `priority` | `varchar(20)` | Yes | `low`, `normal`, `high`, `urgent` |
| `due_at` | `timestamptz` | No | — |
| `started_at` | `timestamptz` | No | — |
| `completed_at` | `timestamptz` | No | — |
| `assigned_to_employee_id` | `uuid` | No | FK → `hr.employee.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, task_type_id) → operations.housekeeping_task_type(tenant_id, id)`; `(tenant_id, schedule_id) → operations.housekeeping_schedule(tenant_id, id)`; `(tenant_id, assigned_to_employee_id) → hr.employee(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_housekeeping_task_number (tenant_id, property_id, task_number)`; `uq_housekeeping_task_tenant_id (tenant_id, id)` for composite FKs; `uq_housekeeping_task_dedupe (tenant_id, source, source_id, task_type_id) WHERE source_id IS NOT NULL`; `ck_task_times (started_at IS NULL OR due_at IS NULL OR started_at >= due_at - interval '1 day')`; `ck_task_complete (status <> 'completed' OR completed_at IS NOT NULL)`; `ck_housekeeping_task_status`; `ck_task_priority`.
**Indexes:** primary key; `ix_housekeeping_task_property (tenant_id, property_id, status, due_at)`; `ix_housekeeping_task_unit (tenant_id, accommodation_unit_id, created_at DESC)`; `ix_housekeeping_task_assignee (tenant_id, assigned_to_employee_id, due_at)`.
**Relationships:** N:1 property, unit, task type, optional schedule/employee; 1:N inspections.
**Business rules:** `source_id` gives idempotency for schedule generation and checkout events. Completion is immutable; a follow-up task is a new row. A completed task changes room status to `clean` through `room_status_log`, or leaves it `dirty` when an inspection is required. No QR/RFID confirmation is used.
