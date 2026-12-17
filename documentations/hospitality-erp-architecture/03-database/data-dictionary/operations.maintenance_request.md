# `operations.maintenance_request`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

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

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, requested_by_employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, assigned_to_employee_id) → hr.employee(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_request_number (tenant_id, property_id, request_number)`; `uq_maintenance_request_tenant_id (tenant_id, id)` for composite FKs; `uq_maintenance_request_scope_id (tenant_id, property_id, id)` for composite FKs; `uq_maintenance_request_dedupe (tenant_id, source_module, source_id) WHERE source_id IS NOT NULL`; `ck_maintenance_request_status`; `ck_maintenance_request_priority`.
**Indexes:** primary key; `ix_maintenance_request_property (tenant_id, property_id, status, requested_at DESC)`; `ix_maintenance_request_asset (tenant_id, asset_id)`; `ix_maintenance_request_unit (tenant_id, accommodation_unit_id)`.
**Relationships:** N:1 property, optional asset/unit/requestor/assignee; 1:N work orders.
**Business rules:** A housekeeping task or inspection failure creates a request with `source_module = 'housekeeping'` or `'inspection'` and `source_id` set to the originating aggregate. No cross-module table write or QR/RFID scan occurs. A request may target an asset, a room unit, both or neither when description-only.
