# `operations.maintenance_asset`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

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

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, category_id) → operations.maintenance_asset_category(tenant_id, id)`; `condition_code → operations.asset_condition(code)`; `(tenant_id, finance_asset_id) → finance.asset(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_asset_number (tenant_id, asset_number)`; `uq_maintenance_asset_tenant_id (tenant_id, id)` for composite FKs; `uq_maintenance_asset_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_maintenance_asset_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_maintenance_asset_property (tenant_id, property_id, status)`; `ix_maintenance_asset_category (tenant_id, category_id)`; `ix_maintenance_asset_finance (tenant_id, finance_asset_id)`.
**Relationships:** N:1 property, optional department/category/finance asset, condition; 1:N condition logs, requests and work orders.
**Business rules:** This is the operational condition/work-history register. Finance owns acquisition cost, accumulated depreciation and disposal accounting; the nullable link only correlates records. `location_reference` is plain text, not a scanned identifier.
