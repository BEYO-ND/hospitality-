# `operations.housekeeping_schedule`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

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

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `(tenant_id, task_type_id) → operations.housekeeping_task_type(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_housekeeping_schedule_number (tenant_id, property_id, schedule_number)`; `uq_housekeeping_schedule_tenant_id (tenant_id, id)` for composite FKs; `ck_schedule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_housekeeping_recurrence`; `ck_housekeeping_schedule_status`. Application-enforced invariant: `accommodation_unit_id` and `accommodation_category_id` are mutually exclusive.
**Indexes:** primary key; `ix_housekeeping_schedule_property (tenant_id, property_id, effective_from)`; `ix_housekeeping_schedule_unit (tenant_id, accommodation_unit_id)`; `ix_housekeeping_schedule_type (tenant_id, task_type_id)`.
**Relationships:** N:1 property, optional unit/category, task type; 1:N tasks.
**Business rules:** Schedules are effective-dated templates. Task generation reads schedules and emits idempotent task-create events; `none` means tasks are created manually or from a checkout event. A schedule never writes PMS tables directly.
