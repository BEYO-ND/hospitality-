# `inventory.reorder_rule`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | No | Null = applies to all properties for the item |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `warehouse_id` | `uuid` | No | Null = all warehouses in scope |
| `reorder_level` | `numeric(18,4)` | Yes | — |
| `reorder_quantity` | `numeric(18,4)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_reorder_quantities (reorder_level >= 0 AND reorder_quantity > 0)`; `ck_reorder_status`.
**Indexes:** primary key; `ix_reorder_item (tenant_id, item_id, status)`; `ix_reorder_warehouse (tenant_id, warehouse_id)`; `ix_reorder_property (tenant_id, property_id)`.
**Relationships:** N:1 item, optional property/warehouse.
**Business rules:** A background job compares `stock_balance.quantity` to `reorder_level` and emits a notification event. This table does not create purchase orders; Procurement owns that decision (BR-INT-02). If both item and rule define a level, the rule's level wins.
