# `operations.maintenance_schedule`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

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

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_schedule_number (tenant_id, property_id, schedule_number)`; `uq_maintenance_schedule_tenant_id (tenant_id, id)` for composite FKs; `ck_maintenance_schedule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_maintenance_recurrence`; `ck_maintenance_schedule_status`. Application-enforced invariant: `asset_id` and `accommodation_unit_id` are mutually exclusive.
**Indexes:** primary key; `ix_maintenance_schedule_property (tenant_id, property_id, status, next_due_date)`; `ix_maintenance_schedule_asset (tenant_id, asset_id)`; `ix_maintenance_schedule_unit (tenant_id, accommodation_unit_id)`.
**Relationships:** N:1 property, optional asset/unit; 1:N schedule runs.
**Business rules:** Preventive schedules generate runs with idempotent due dates. `next_due_date` is advanced only after a run is generated or explicitly skipped; the schedule row itself is not rewritten to hide history.
