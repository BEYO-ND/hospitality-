# `inventory.warehouse`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | — |
| `warehouse_type` | `varchar(30)` | Yes | `main_store`, `kitchen`, `linen`, `maintenance`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_warehouse_code (tenant_id, property_id, code)`; `uq_warehouse_tenant_id (tenant_id, id)`; `uq_warehouse_scope_id (tenant_id, property_id, id)`; `ck_warehouse_type`; `ck_warehouse_status`.
**Indexes:** primary key; `ix_warehouse_property (tenant_id, property_id)`; `ix_warehouse_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N locations; 1:N movements; 1:N balances.
**Business rules:** A warehouse belongs to exactly one property. `linen` is a configurable warehouse type, not a QR/RFID tag and not an A-06 condition model.
