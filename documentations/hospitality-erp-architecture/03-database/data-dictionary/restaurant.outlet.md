# `restaurant.outlet`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` where restaurant is its own department |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | — |
| `outlet_type` | `varchar(30)` | Yes | `restaurant`, `bar`, `cafe`, `room_service`, `banquet`, `other` |
| `service_charge_policy_code` | `varchar(40)` | No | Tenant-defined policy; no hardcoded percentage |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_outlet_code (tenant_id, property_id, code)`; `uq_outlet_tenant_id (tenant_id, id)`; `uq_outlet_scope_id (tenant_id, property_id, id)`; `ck_outlet_type`; `ck_outlet_status`.
**Indexes:** primary key; `ix_outlet_property (tenant_id, property_id)`; `ix_outlet_code (tenant_id, property_id, code)`; `ix_outlet_department (tenant_id, department_id)`.
**Relationships:** N:1 property, optional department; 1:N menus, menu items, sales orders, waste records.
**Business rules:** An outlet is the POS/service boundary inside a property. It inherits tenant currency and timezone (R-07, R-15). A room-service outlet still uses the same model; folio charging is governed by DB-05 authorization, not by outlet type alone.
