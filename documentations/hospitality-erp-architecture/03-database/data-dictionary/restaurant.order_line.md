# `restaurant.order_line`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `idempotency_key` | `varchar(120)` | Yes | Unique per order; POS line key or event id |
| `line_no` | `integer` | Yes | — |
| `menu_item_id` | `uuid` | No | Null for package/custom lines |
| `meal_package_revision_id` | `uuid` | No | Deferred FK → `restaurant.meal_package_revision.id` (DB-07) |
| `recipe_version_id` | `uuid` | No | Deferred FK → `restaurant.recipe_version.id` (DB-07) |
| `description` | `varchar(255)` | Yes | Snapshot of item/package name |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_price` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `discount_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_rate` | `numeric(12,6)` | Yes | Default `0`; summary snapshot |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0`; must equal sum of tax lines |
| `line_total` | `numeric(18,4)` | Yes | `(unit_price * quantity) - discount_amount + tax_amount` |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `status` | `varchar(20)` | Yes | `active`, `cancelled` |
| `notes` | `text` | No | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, meal_package_revision_id) → restaurant.meal_package_revision(tenant_id, id)`; `(tenant_id, recipe_version_id) → restaurant.recipe_version(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_order_line_idempotency (tenant_id, sales_order_id, idempotency_key)`; `uq_order_line_no (tenant_id, sales_order_id, line_no)`; `uq_order_line_tenant_id (tenant_id, id)`; `uq_order_line_scope_id (tenant_id, property_id, id)`; `ck_order_line_amounts (quantity > 0 AND unit_price >= 0 AND discount_amount >= 0 AND tax_amount >= 0)`; `ck_order_line_status`.
**Indexes:** primary key; `ix_order_line_order (tenant_id, sales_order_id, line_no)`; `ix_order_line_item (tenant_id, menu_item_id)`; `ix_order_line_package (tenant_id, meal_package_revision_id)`; `ix_order_line_recipe (tenant_id, recipe_version_id)`.
**Relationships:** N:1 sales order, optional item/package version/recipe version/tax code; 1:N tax lines, discounts, ticket lines, ingredient consumption.
**Business rules:** All prices, discounts, taxes and version references are snapshotted exactly as ordered (BR-RES-06). The package-revision/recipe-version FKs are resolved by DB-07; R-20 keeps the current package editable while preserving revision history. Cancelled lines are not deleted. Duplicate POS/event delivery is blocked by `idempotency_key`.
