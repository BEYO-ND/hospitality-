# `restaurant.menu_item`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | Yes | FK → `restaurant.outlet.id` |
| `code` | `varchar(40)` | Yes | Unique within outlet |
| `name` | `varchar(160)` | Yes | — |
| `description` | `text` | No | — |
| `item_type` | `varchar(30)` | Yes | `food`, `beverage`, `package_component`, `other` |
| `is_stock_tracked` | `boolean` | Yes | Default `false` |
| `inventory_item_id` | `uuid` | No | Tenant-aware FK confirmed by DB-08 → `inventory.item.id` |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_menu_item_code (tenant_id, outlet_id, code)`; `uq_menu_item_tenant_id (tenant_id, id)`; `ck_menu_item_status`.
**Indexes:** primary key; `ix_menu_item_outlet (tenant_id, outlet_id)`; `ix_menu_item_inventory (tenant_id, inventory_item_id)`; `ix_menu_item_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 outlet; N:1 optional inventory item/tax code; 1:N prices; 1:N section links; 1:N order lines.
**Business rules:** A menu item is a master record; its current price is not stored here. Inventory linkage is optional and owned by Inventory. Tax code provides a default only; the applied rate is snapshotted on the order line (R-09).
