# `operations.maintenance_schedule_run`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `maintenance_schedule_id` | `uuid` | Yes | FK → `operations.maintenance_schedule.id` |
| `due_date` | `date` | Yes | — |
| `work_order_id` | `uuid` | No | FK → `operations.work_order.id` |
| `status` | `varchar(20)` | Yes | `planned`, `generated`, `skipped`, `cancelled` |
| `generated_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, maintenance_schedule_id) → operations.maintenance_schedule(tenant_id, id)`; `(tenant_id, property_id, work_order_id) → operations.work_order(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_schedule_run (tenant_id, maintenance_schedule_id, due_date)`; `ck_schedule_run_generated (status <> 'generated' OR (work_order_id IS NOT NULL AND generated_at IS NOT NULL))`; `ck_maintenance_schedule_run_status`.
**Indexes:** primary key; `ix_schedule_run_schedule (tenant_id, maintenance_schedule_id, due_date)`; `ix_schedule_run_work_order (tenant_id, work_order_id)`.
**Relationships:** N:1 schedule, optional work order.
**Business rules:** One run per schedule per due date prevents duplicate preventive work orders. A skipped or cancelled run retains its history and never deletes the row. Generated work orders carry `work_order_type = 'preventive'`.
