# `inventory.location`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `code` | `varchar(40)` | Yes | Unique within warehouse |
| `name` | `varchar(120)` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`.
**Constraints:** `uq_location_code (tenant_id, warehouse_id, code)`; `uq_location_tenant_id (tenant_id, id)`; `uq_location_scope_id (tenant_id, property_id, id)`; `ck_location_status`.
**Indexes:** primary key; `ix_location_warehouse (tenant_id, warehouse_id)`; `ix_location_code (tenant_id, warehouse_id, code)`.
**Relationships:** N:1 warehouse; 1:N movements; 1:N balances.
**Business rules:** Location is the finest storage placement. A location cannot belong to a warehouse in another property; the composite FK enforces this.
