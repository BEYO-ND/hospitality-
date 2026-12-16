# Logical Model — Housekeeping and Maintenance (C13)

**Document ID:** DB-13
**Status:** Logical model for review. ERD C13 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This schema covers modules K and L: room/villa cleaning schedules and tasks, authoritative housekeeping room status, inspections, maintenance requests, work orders, preventive schedules, the operational asset register and condition/cost history. PMS owns the physical unit and reservation status; C13 owns the housekeeping state and publishes it to PMS through the approved interface. Finance owns fixed-asset cost and depreciation; the operational asset register links to `finance.asset` but never duplicates cost. Inventory owns stock movements; work orders store returned movement ids only. Procurement owns supplier invoices; Finance alone posts repair costs and returns journal references. No QR/RFID, external maintenance platform, payment gateway or third-party business integration is modelled. Amounts are always in the tenant currency (R-07). Reports are derived read models (R-18 remains proposed).

---

## 1. `operations.housekeeping_status` — global lookup

**Owner:** K Housekeeping · **Tenant-owned:** No · **PK:** `code varchar(30)`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `clean`, `dirty`, `in_progress`, `inspected`, `out_of_order` |
| `name` | `varchar(80)` | Yes | — |
| `is_available` | `boolean` | Yes | True only for `clean` and `inspected` |
| `sort_order` | `integer` | Yes | — |

**FKs:** none.
**Constraints:** primary key `code`; `ck_housekeeping_status_availability ((code IN ('clean','inspected')) = is_available)`.
**Indexes:** primary key.
**Relationships:** 1:N room statuses; 1:N status logs as source and target.
**Business rules:** This lookup defines the C13 room-state vocabulary. It is not a reservation status; PMS continues to own booking lifecycle. `out_of_order`, `dirty` and `in_progress` are not available for new occupancy. No QR/RFID scan writes this table.

---

## 2. `operations.asset_condition` — global lookup

**Owner:** L Maintenance · **Tenant-owned:** No · **PK:** `code varchar(30)`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `good`, `fair`, `poor`, `out_of_service` |
| `name` | `varchar(80)` | Yes | — |
| `is_operational` | `boolean` | Yes | False only for `out_of_service` |
| `sort_order` | `integer` | Yes | — |

**FKs:** none.
**Constraints:** primary key `code`; `ck_asset_condition_operational ((code <> 'out_of_service') = is_operational)`.
**Indexes:** primary key.
**Relationships:** 1:N maintenance assets; 1:N condition logs as source and target.
**Business rules:** Condition is recorded by explicit state and append-only logs, not by QR/RFID tag. `out_of_service` requires a maintenance request and may trigger a PMS availability block through the interface.

---

## 3. `operations.room_status`

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `status_code` | `varchar(30)` | Yes | FK → `operations.housekeeping_status.code` |
| `status_changed_at` | `timestamptz` | Yes | — |
| `source` | `varchar(30)` | Yes | `housekeeping`, `pms`, `maintenance`, `manual` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `status_code → operations.housekeeping_status(code)`; `created_by → identity.user(id)`.
**Constraints:** `uq_room_status (tenant_id, property_id, accommodation_unit_id)`; `uq_room_status_tenant_id (tenant_id, id)` for composite FKs; `ck_room_status_source`.
**Indexes:** primary key; `ix_room_status_property (tenant_id, property_id, status_code)`; `ix_room_status_unit (tenant_id, accommodation_unit_id)`.
**Relationships:** N:1 property, accommodation unit, status; 1:N status logs.
**Business rules:** Exactly one current housekeeping-state row exists per PMS accommodation unit. This is the authoritative room status; PMS does not duplicate it on `pms.accommodation_unit`. Every change appends `operations.room_status_log` and emits an idempotent room-status event to PMS through the outbox.

---

## 4. `operations.room_status_log`

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `room_status_id` | `uuid` | Yes | FK → `operations.room_status.id` |
| `from_code` | `varchar(30)` | Yes | FK → `operations.housekeeping_status.code` |
| `to_code` | `varchar(30)` | Yes | FK → `operations.housekeeping_status.code` |
| `reason` | `varchar(120)` | No | e.g. `checkout`, `cleaning_completed`, `inspection_failed` |
| `occurred_at` | `timestamptz` | Yes | — |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `correlation_id` | `uuid` | No | Links to the outbox event |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, room_status_id) → operations.room_status(tenant_id, id)`; `from_code`, `to_code → operations.housekeeping_status(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_room_status_log_change (from_code <> to_code)`.
**Indexes:** primary key; `ix_room_status_log_unit (tenant_id, accommodation_unit_id, occurred_at DESC)`; `ix_room_status_log_status (tenant_id, room_status_id, occurred_at DESC)`.
**Relationships:** N:1 accommodation unit, room status, source/target status, changing user.
**Business rules:** Append-only and immutable. The current `room_status` row is updated in the same transaction. The `correlation_id` ties each state change to the room-status event consumed by PMS.

---

## 5. `operations.housekeeping_task_type`

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | e.g. `checkout_clean`, `stay_over_clean`, `deep_clean` |
| `default_duration_minutes` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_housekeeping_task_type_code (tenant_id, code)`; `uq_housekeeping_task_type_tenant_id (tenant_id, id)` for composite FKs; `ck_task_type_duration (default_duration_minutes >= 0)`; `ck_housekeeping_task_type_status`.
**Indexes:** primary key; `ix_housekeeping_task_type_code (tenant_id, code)`.
**Relationships:** 1:N schedules and tasks.
**Business rules:** Tenant-defined task catalogue. No QR/RFID instruction tag is stored.

---

## 6. `operations.housekeeping_schedule`

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | No | Specific unit; null for category-wide schedule |
| `accommodation_category_id` | `uuid` | No | FK → `pms.accommodation_category.id` |
| `task_type_id` | `uuid` | Yes | FK → `operations.housekeeping_task_type.id` |
| `schedule_number` | `varchar(60)` | Yes | Unique within property |
| `recurrence_rule` | `varchar(30)` | Yes | `daily`, `weekly`, `on_checkout`, `on_request`, `none` |
| `preferred_time` | `time` | No | — |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `(tenant_id, task_type_id) → operations.housekeeping_task_type(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_housekeeping_schedule_number (tenant_id, property_id, schedule_number)`; `uq_housekeeping_schedule_tenant_id (tenant_id, id)` for composite FKs; `ck_schedule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_housekeeping_recurrence`; `ck_housekeeping_schedule_status`. Application-enforced invariant: `accommodation_unit_id` and `accommodation_category_id` are mutually exclusive.
**Indexes:** primary key; `ix_housekeeping_schedule_property (tenant_id, property_id, effective_from)`; `ix_housekeeping_schedule_unit (tenant_id, accommodation_unit_id)`; `ix_housekeeping_schedule_type (tenant_id, task_type_id)`.
**Relationships:** N:1 property, optional unit/category, task type; 1:N tasks.
**Business rules:** Schedules are effective-dated templates. Task generation reads schedules and emits idempotent task-create events; `none` means tasks are created manually or from a checkout event. A schedule never writes PMS tables directly.

---

## 7. `operations.housekeeping_task`

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, task_type_id) → operations.housekeeping_task_type(tenant_id, id)`; `(tenant_id, schedule_id) → operations.housekeeping_schedule(tenant_id, id)`; `(tenant_id, assigned_to_employee_id) → hr.employee(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_housekeeping_task_number (tenant_id, property_id, task_number)`; `uq_housekeeping_task_tenant_id (tenant_id, id)` for composite FKs; `uq_housekeeping_task_dedupe (tenant_id, source, source_id, task_type_id) WHERE source_id IS NOT NULL`; `ck_task_times (started_at IS NULL OR due_at IS NULL OR started_at >= due_at - interval '1 day')`; `ck_task_complete (status <> 'completed' OR completed_at IS NOT NULL)`; `ck_housekeeping_task_status`; `ck_task_priority`.
**Indexes:** primary key; `ix_housekeeping_task_property (tenant_id, property_id, status, due_at)`; `ix_housekeeping_task_unit (tenant_id, accommodation_unit_id, created_at DESC)`; `ix_housekeeping_task_assignee (tenant_id, assigned_to_employee_id, due_at)`.
**Relationships:** N:1 property, unit, task type, optional schedule/employee; 1:N inspections.
**Business rules:** `source_id` gives idempotency for schedule generation and checkout events. Completion is immutable; a follow-up task is a new row. A completed task changes room status to `clean` through `room_status_log`, or leaves it `dirty` when an inspection is required. No QR/RFID confirmation is used.

---

## 8. `operations.room_inspection`

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, housekeeping_task_id) → operations.housekeeping_task(tenant_id, id)`; `(tenant_id, inspector_employee_id) → hr.employee(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_room_inspection_number (tenant_id, property_id, inspection_number)`; `uq_room_inspection_tenant_id (tenant_id, id)` for composite FKs; `ck_inspection_complete (status <> 'completed' OR inspected_at IS NOT NULL)`; `ck_inspection_result`; `ck_room_inspection_status`.
**Indexes:** primary key; `ix_room_inspection_unit (tenant_id, accommodation_unit_id, inspected_at DESC)`; `ix_room_inspection_task (tenant_id, housekeeping_task_id)`.
**Relationships:** N:1 property, unit, optional task/inspector; 1:N items.
**Business rules:** A `pass` moves the room status to `inspected`; `fail` keeps it `dirty` and creates a new task with source `inspection_followup`. A completed inspection is immutable. No external inspection platform or QR/RFID scan is used.

---

## 9. `operations.room_inspection_item`

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `room_inspection_id` | `uuid` | Yes | FK → `operations.room_inspection.id` |
| `line_no` | `integer` | Yes | — |
| `item_name` | `varchar(160)` | Yes | e.g. `linen`, `floor`, `bathroom` |
| `result` | `varchar(20)` | Yes | `pass`, `fail`, `not_applicable` |
| `notes` | `text` | No | — |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, room_inspection_id) → operations.room_inspection(tenant_id, id)`.
**Constraints:** `uq_room_inspection_item (tenant_id, room_inspection_id, line_no)`; `ck_inspection_item_result`.
**Indexes:** primary key; `ix_inspection_item_inspection (tenant_id, room_inspection_id, line_no)`.
**Relationships:** N:1 inspection.
**Business rules:** Item names are free-text checklist entries captured with the inspection; no separate template table is required in v1. Rows are immutable once the inspection is completed.

---

## 10. `operations.maintenance_asset_category`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_category_id` | `uuid` | No | Null = top-level |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, parent_category_id) → operations.maintenance_asset_category(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_asset_category_code (tenant_id, code)`; `uq_maintenance_asset_category_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_category_no_self_parent (parent_category_id <> id)`; `ck_maintenance_asset_category_status`.
**Indexes:** primary key; `ix_maintenance_asset_category_parent (tenant_id, parent_category_id)`; `ix_maintenance_asset_category_code (tenant_id, code)`.
**Relationships:** self-referencing 1:N; 1:N maintenance assets.
**Business rules:** Operational classification only. Useful life and depreciation policy belong to `finance.asset_category` (DB-11), not here.

---

## 11. `operations.maintenance_asset`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `asset_number` | `varchar(60)` | Yes | Unique within tenant |
| `category_id` | `uuid` | Yes | FK → `operations.maintenance_asset_category.id` |
| `name` | `varchar(200)` | Yes | — |
| `location_reference` | `varchar(200)` | No | Text location; no QR/RFID tag |
| `serial_number` | `varchar(120)` | No | — |
| `condition_code` | `varchar(30)` | Yes | FK → `operations.asset_condition.code` |
| `installed_at` | `date` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive`, `disposed` |
| `finance_asset_id` | `uuid` | No | FK → `finance.asset.id`; nullable link (DB-11) |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, category_id) → operations.maintenance_asset_category(tenant_id, id)`; `condition_code → operations.asset_condition(code)`; `(tenant_id, finance_asset_id) → finance.asset(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_asset_number (tenant_id, asset_number)`; `uq_maintenance_asset_tenant_id (tenant_id, id)` for composite FKs; `uq_maintenance_asset_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_maintenance_asset_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_maintenance_asset_property (tenant_id, property_id, status)`; `ix_maintenance_asset_category (tenant_id, category_id)`; `ix_maintenance_asset_finance (tenant_id, finance_asset_id)`.
**Relationships:** N:1 property, optional department/category/finance asset, condition; 1:N condition logs, requests and work orders.
**Business rules:** This is the operational condition/work-history register. Finance owns acquisition cost, accumulated depreciation and disposal accounting; the nullable link only correlates records. `location_reference` is plain text, not a scanned identifier.

---

## 12. `operations.asset_condition_log`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `asset_id` | `uuid` | Yes | FK → `operations.maintenance_asset.id` |
| `from_code` | `varchar(30)` | Yes | FK → `operations.asset_condition.code` |
| `to_code` | `varchar(30)` | Yes | FK → `operations.asset_condition.code` |
| `reason` | `varchar(120)` | No | — |
| `occurred_at` | `timestamptz` | Yes | — |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `correlation_id` | `uuid` | No | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `from_code`, `to_code → operations.asset_condition(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_asset_condition_log_change (from_code <> to_code)`.
**Indexes:** primary key; `ix_asset_condition_log_asset (tenant_id, asset_id, occurred_at DESC)`; `ix_asset_condition_log_property (tenant_id, property_id, occurred_at DESC)`.
**Relationships:** N:1 asset, source/target condition, changing user.
**Business rules:** Append-only and immutable. The asset's current `condition_code` is updated in the same transaction. `out_of_service` creates a maintenance request and may request a PMS availability block through the interface, never by direct PMS write.

---

## 13. `operations.maintenance_request`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `asset_id` | `uuid` | No | FK → `operations.maintenance_asset.id` |
| `accommodation_unit_id` | `uuid` | No | FK → `pms.accommodation_unit.id`; in-room fault |
| `request_number` | `varchar(60)` | Yes | Unique within property |
| `source_module` | `varchar(40)` | Yes | `housekeeping`, `pms`, `guest`, `inspection`, `manual`, `other` |
| `source_id` | `uuid` | No | Aggregate id in the source module; not a DB FK |
| `title` | `varchar(200)` | Yes | — |
| `description` | `text` | No | — |
| `priority` | `varchar(20)` | Yes | `low`, `normal`, `high`, `urgent` |
| `status` | `varchar(20)` | Yes | `draft`, `open`, `assigned`, `in_progress`, `resolved`, `cancelled` |
| `requested_at` | `timestamptz` | Yes | — |
| `requested_by_employee_id` | `uuid` | No | FK → `hr.employee.id` |
| `assigned_to_employee_id` | `uuid` | No | FK → `hr.employee.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, requested_by_employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, assigned_to_employee_id) → hr.employee(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_request_number (tenant_id, property_id, request_number)`; `uq_maintenance_request_tenant_id (tenant_id, id)` for composite FKs; `uq_maintenance_request_scope_id (tenant_id, property_id, id)` for composite FKs; `uq_maintenance_request_dedupe (tenant_id, source_module, source_id) WHERE source_id IS NOT NULL`; `ck_maintenance_request_status`; `ck_maintenance_request_priority`.
**Indexes:** primary key; `ix_maintenance_request_property (tenant_id, property_id, status, requested_at DESC)`; `ix_maintenance_request_asset (tenant_id, asset_id)`; `ix_maintenance_request_unit (tenant_id, accommodation_unit_id)`.
**Relationships:** N:1 property, optional asset/unit/requestor/assignee; 1:N work orders.
**Business rules:** A housekeeping task or inspection failure creates a request with `source_module = 'housekeeping'` or `'inspection'` and `source_id` set to the originating aggregate. No cross-module table write or QR/RFID scan occurs. A request may target an asset, a room unit, both or neither when description-only.

---

## 14. `operations.work_order`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `work_order_number` | `varchar(60)` | Yes | Unique within property |
| `maintenance_request_id` | `uuid` | No | FK → `operations.maintenance_request.id` |
| `asset_id` | `uuid` | No | FK → `operations.maintenance_asset.id` |
| `accommodation_unit_id` | `uuid` | No | FK → `pms.accommodation_unit.id` |
| `work_order_type` | `varchar(30)` | Yes | `corrective`, `preventive`, `inspection_followup`, `other` |
| `status` | `varchar(20)` | Yes | `draft`, `scheduled`, `in_progress`, `completed`, `cancelled` |
| `priority` | `varchar(20)` | Yes | `low`, `normal`, `high`, `urgent` |
| `assigned_to_employee_id` | `uuid` | No | FK → `hr.employee.id` |
| `supplier_id` | `uuid` | No | FK → `procurement.supplier.id`; outsourced repair |
| `scheduled_at` | `timestamptz` | No | — |
| `started_at` | `timestamptz` | No | — |
| `completed_at` | `timestamptz` | No | — |
| `resolution_notes` | `text` | No | — |
| `estimated_cost` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `total_cost` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `supplier_invoice_id` | `uuid` | No | FK → `procurement.supplier_invoice.id` |
| `journal_line_id` | `uuid` | No | FK → `finance.journal_line.id`; set by Finance |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, maintenance_request_id) → operations.maintenance_request(tenant_id, property_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, assigned_to_employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `(tenant_id, journal_line_id) → finance.journal_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_work_order_number (tenant_id, property_id, work_order_number)`; `uq_work_order_tenant_id (tenant_id, id)` for composite FKs; `uq_work_order_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_work_order_costs (estimated_cost >= 0 AND total_cost >= 0)`; `ck_work_order_dates (started_at IS NULL OR scheduled_at IS NULL OR started_at >= scheduled_at - interval '1 day')`; `ck_work_order_complete (status <> 'completed' OR completed_at IS NOT NULL)`; `ck_work_order_status`; `ck_work_order_priority`. Application-enforced invariant: outsourced repair requires `supplier_id`.
**Indexes:** primary key; `ix_work_order_property (tenant_id, property_id, status, scheduled_at)`; `ix_work_order_request (tenant_id, maintenance_request_id)`; `ix_work_order_asset (tenant_id, asset_id, completed_at DESC)`; `ix_work_order_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 property, optional request/asset/unit/employee/supplier/invoice/journal line; 1:N lines.
**Business rules:** Repair cost is posted by Finance through the approved interface; Operations stores the returned `journal_line_id` and never writes a journal. Outsourced work uses a Procurement supplier invoice. Completion emits an idempotent event to update request status and, where needed, asset condition. No external maintenance platform is integrated.

---

## 15. `operations.work_order_line`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `work_order_id` | `uuid` | Yes | FK → `operations.work_order.id` |
| `line_no` | `integer` | Yes | — |
| `description` | `varchar(255)` | Yes | — |
| `labor_hours` | `numeric(10,2)` | No | — |
| `labor_rate` | `numeric(18,4)` | No | Tenant currency |
| `part_item_id` | `uuid` | No | FK → `inventory.item.id` |
| `quantity` | `numeric(12,4)` | No | — |
| `unit_cost` | `numeric(18,4)` | No | Tenant currency |
| `line_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id`; returned by Inventory |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, work_order_id) → operations.work_order(tenant_id, property_id, id)`; `(tenant_id, part_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_work_order_line (tenant_id, work_order_id, line_no)`; `ck_work_order_line_amounts (line_cost >= 0 AND (labor_hours IS NULL OR labor_hours >= 0) AND (labor_rate IS NULL OR labor_rate >= 0) AND (quantity IS NULL OR quantity >= 0) AND (unit_cost IS NULL OR unit_cost >= 0))`; application-enforced invariant: `part_item_id` requires `quantity` and `unit_cost`.
**Indexes:** primary key; `ix_work_order_line_work_order (tenant_id, work_order_id, line_no)`; `ix_work_order_line_item (tenant_id, part_item_id)`; `ix_work_order_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 work order, optional item/movement.
**Business rules:** Part consumption is requested from Inventory through an approved interface; this line stores only the returned `stock_movement_id`. Sum of `line_cost` must equal `work_order.total_cost`, enforced on write. A completed work order's lines are immutable.

---

## 16. `operations.maintenance_schedule`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `asset_id` | `uuid` | No | FK → `operations.maintenance_asset.id` |
| `accommodation_unit_id` | `uuid` | No | FK → `pms.accommodation_unit.id` |
| `schedule_number` | `varchar(60)` | Yes | Unique within property |
| `schedule_type` | `varchar(30)` | Yes | `preventive`, `inspection`, `other` |
| `recurrence_rule` | `varchar(30)` | Yes | `daily`, `weekly`, `monthly`, `quarterly`, `annual` |
| `next_due_date` | `date` | Yes | — |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_schedule_number (tenant_id, property_id, schedule_number)`; `uq_maintenance_schedule_tenant_id (tenant_id, id)` for composite FKs; `ck_maintenance_schedule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_maintenance_recurrence`; `ck_maintenance_schedule_status`. Application-enforced invariant: `asset_id` and `accommodation_unit_id` are mutually exclusive.
**Indexes:** primary key; `ix_maintenance_schedule_property (tenant_id, property_id, status, next_due_date)`; `ix_maintenance_schedule_asset (tenant_id, asset_id)`; `ix_maintenance_schedule_unit (tenant_id, accommodation_unit_id)`.
**Relationships:** N:1 property, optional asset/unit; 1:N schedule runs.
**Business rules:** Preventive schedules generate runs with idempotent due dates. `next_due_date` is advanced only after a run is generated or explicitly skipped; the schedule row itself is not rewritten to hide history.

---

## 17. `operations.maintenance_schedule_run`

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, maintenance_schedule_id) → operations.maintenance_schedule(tenant_id, id)`; `(tenant_id, property_id, work_order_id) → operations.work_order(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_schedule_run (tenant_id, maintenance_schedule_id, due_date)`; `ck_schedule_run_generated (status <> 'generated' OR (work_order_id IS NOT NULL AND generated_at IS NOT NULL))`; `ck_maintenance_schedule_run_status`.
**Indexes:** primary key; `ix_schedule_run_schedule (tenant_id, maintenance_schedule_id, due_date)`; `ix_schedule_run_work_order (tenant_id, work_order_id)`.
**Relationships:** N:1 schedule, optional work order.
**Business rules:** One run per schedule per due date prevents duplicate preventive work orders. A skipped or cancelled run retains its history and never deletes the row. Generated work orders carry `work_order_type = 'preventive'`.

---

## 18. Review checklist for C13

- [x] Covers module K: schedules, room/villa cleaning tasks, authoritative room status, inspections, maintenance notifications and reporting inputs.
- [x] Covers module L: asset register/categories, requests, work orders, preventive schedules, repair costs, depreciation reference and history.
- [x] Housekeeping state is owned here; PMS receives room-status events and keeps only unit `active`/`inactive` plus reservation status (DB-04, A03).
- [x] Operational asset register is separate from `finance.asset`; DB-11 owns cost and depreciation, with a nullable link only.
- [x] Repair costs are posted by Finance through the approved interface; Work Orders store returned `finance.journal_line` references only.
- [x] Part consumption is requested from Inventory; Work Orders store returned `inventory.stock_movement` references only.
- [x] Outsourced repairs use Procurement supplier invoices; no external maintenance or laundry platform is integrated.
- [x] Tenant-aware FKs to `pms.accommodation_unit`, `pms.accommodation_category`, `hr.employee`, `inventory.item`, `inventory.stock_movement`, `procurement.supplier`, `procurement.supplier_invoice`, `finance.asset` and `finance.journal_line` are explicit.
- [x] Composite FK targets are supported by `uq_unit_scope_id` in DB-04 and `uq_work_order_scope_id` in this model.
- [x] Status changes, condition changes and inspection results are append-only; generated preventive runs are idempotent by due date.
- [x] No QR/RFID is used; `location_reference` and `receipt`/tag concepts are text only.
- [x] Single tenant currency; no FX tables or external FX provider (R-07).
- [x] Notifications are emitted as internal events for module N to deliver; this schema owns no email/SMS infrastructure.
- [x] Reports remain derived read models; no operational report table is created (R-18 proposed).
- [ ] Entity names approved before C13 ERD is drawn.
