# `operations.room_inspection`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `housekeeping_task_id` | `uuid` | No | FK → `operations.housekeeping_task.id` |
| `inspection_number` | `varchar(60)` | Yes | Unique within property |
| `inspector_employee_id` | `uuid` | No | FK → `hr.employee.id` |
| `inspected_at` | `timestamptz` | No | — |
| `result` | `varchar(20)` | Yes | `pass`, `fail`, `conditional` |
| `status` | `varchar(20)` | Yes | `draft`, `completed` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, housekeeping_task_id) → operations.housekeeping_task(tenant_id, id)`; `(tenant_id, inspector_employee_id) → hr.employee(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_room_inspection_number (tenant_id, property_id, inspection_number)`; `uq_room_inspection_tenant_id (tenant_id, id)` for composite FKs; `ck_inspection_complete (status <> 'completed' OR inspected_at IS NOT NULL)`; `ck_inspection_result`; `ck_room_inspection_status`.
**Indexes:** primary key; `ix_room_inspection_unit (tenant_id, accommodation_unit_id, inspected_at DESC)`; `ix_room_inspection_task (tenant_id, housekeeping_task_id)`.
**Relationships:** N:1 property, unit, optional task/inspector; 1:N items.
**Business rules:** A `pass` moves the room status to `inspected`; `fail` keeps it `dirty` and creates a new task with source `inspection_followup`. A completed inspection is immutable. No external inspection platform or QR/RFID scan is used.
