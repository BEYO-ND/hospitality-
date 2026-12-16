# Logical Model — Inventory (C08)

**Document ID:** DB-08
**Status:** Logical model for review. ERD C08 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This group owns categories, UOM/conversions, items, warehouses, locations, batches, posted stock movements, balances, cost layers, counts and reorder rules. Restaurant, Procurement and Laundry request movements through approved interfaces; they never write inventory tables directly. R-04 applies: weighted-average costing is active in v1; the schema leaves room for FIFO later. No QR/RFID is used. Linen is a supported category per BR-INV-02; explicit condition states are owned by DB-10 per R-21.

---

## 1. `inventory.category`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_category_id` | `uuid` | No | Null for a root category |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(120)` | Yes | e.g. `food`, `beverage`, `linen` |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, parent_category_id) → inventory.category(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_category_code (tenant_id, code)`; `uq_category_tenant_id (tenant_id, id)`; `ck_category_no_self_parent (parent_category_id <> id)`; `ck_category_status`.
**Indexes:** primary key; `ix_category_parent (tenant_id, parent_category_id)`; `ix_category_code (tenant_id, code)`.
**Relationships:** self-referencing 1:N parent-child; 1:N items.
**Business rules:** Categories are tenant-wide, configurable, and support food, beverages, cleaning materials, hotel supplies, linen and maintenance supplies (BR-INV-02). Parent-child cycles are rejected by application logic. No QR/RFID or laundry-specific condition logic is embedded in a category.

---

## 2. `inventory.uom`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(20)` | Yes | Unique within tenant, e.g. `EA`, `KG`, `L` |
| `name` | `varchar(120)` | Yes | — |
| `dimension` | `varchar(30)` | Yes | `quantity`, `weight`, `volume`, `length`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** none other than `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_uom_code (tenant_id, code)`; `uq_uom_tenant_id (tenant_id, id)` for composite FKs; `ck_uom_status`.
**Indexes:** primary key; `ix_uom_code (tenant_id, code)`; `ix_uom_dimension (tenant_id, dimension)`.
**Relationships:** 1:N conversions as source; 1:N conversions as target; 1:N items; 1:N movements.
**Business rules:** UOM codes are tenant-defined; no global unit table is imposed. Conversions are required before cross-UOM movements are posted (BR-INV-01).

---

## 3. `inventory.uom_conversion`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `from_uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `to_uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `factor` | `numeric(18,6)` | Yes | 1 `from_uom` = `factor` `to_uom` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, from_uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, to_uom_id) → inventory.uom(tenant_id, id)`.
**Constraints:** `uq_uom_conversion (tenant_id, from_uom_id, to_uom_id, effective_from)`; `ck_uom_conversion (from_uom_id <> to_uom_id AND factor > 0)`; `ck_uom_conversion_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_uom_conversion_from (tenant_id, from_uom_id)`; `ix_uom_conversion_to (tenant_id, to_uom_id)`.
**Relationships:** N:1 source UOM; N:1 target UOM.
**Business rules:** Conversion factors are effective-dated and immutable once used by a posted movement. Cross-dimension conversion is rejected by application logic. Historical movements keep their own UOM and quantity; no conversion is recalculated later.

---

## 4. `inventory.item`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | No | Null = tenant-wide catalog item |
| `category_id` | `uuid` | Yes | FK → `inventory.category.id` |
| `base_uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `code` | `varchar(60)` | Yes | Unique within scope |
| `name` | `varchar(160)` | Yes | — |
| `description` | `text` | No | — |
| `valuation_method` | `varchar(30)` | Yes | `weighted_average` in v1; `fifo` reserved for later |
| `is_stock_tracked` | `boolean` | Yes | Default `true` |
| `is_batch_tracked` | `boolean` | Yes | Default `false` |
| `is_expiry_tracked` | `boolean` | Yes | Default `false`; requires batch tracking |
| `reorder_level` | `numeric(18,4)` | No | Default alert threshold |
| `standard_cost` | `numeric(18,4)` | No | Planning value; not the ledger valuation |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, category_id) → inventory.category(tenant_id, id)`; `(tenant_id, base_uom_id) → inventory.uom(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_item_code (tenant_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), code)`; `uq_item_tenant_id (tenant_id, id)` for composite FKs; `uq_item_scope_id (tenant_id, property_id, id)`; `ck_item_valuation_method`; `ck_item_tracking (is_expiry_tracked = false OR is_batch_tracked = true)`; `ck_item_costs (standard_cost IS NULL OR standard_cost >= 0)`.
**Indexes:** primary key; `ix_item_category (tenant_id, category_id)`; `ix_item_property (tenant_id, property_id)`; `ix_item_code (tenant_id, code)`.
**Relationships:** N:1 optional property, category, base UOM; 1:N batches, movements, balances, reorder rules.
**Business rules:** Resolves deferred FKs from DB-06/DB-07. A property-specific item never shares its code with another item in the same property; a tenant-wide item code is unique across the tenant. A property-specific item is usable only in that property; a tenant-wide item is usable in any property. Child stock tables enforce this with a property-match trigger because `property_id` may be null here. `valuation_method = 'fifo'` is reserved but not enabled in v1 (R-04). Single tenant currency: `standard_cost` has no currency column (R-07). Expiry tracking requires batch tracking.

---

## 5. `inventory.warehouse`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_warehouse_code (tenant_id, property_id, code)`; `uq_warehouse_tenant_id (tenant_id, id)`; `uq_warehouse_scope_id (tenant_id, property_id, id)`; `ck_warehouse_type`; `ck_warehouse_status`.
**Indexes:** primary key; `ix_warehouse_property (tenant_id, property_id)`; `ix_warehouse_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N locations; 1:N movements; 1:N balances.
**Business rules:** A warehouse belongs to exactly one property. `linen` is a configurable warehouse type, not a QR/RFID tag and not an A-06 condition model.

---

## 6. `inventory.location`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `code` | `varchar(40)` | Yes | Unique within warehouse |
| `name` | `varchar(120)` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`.
**Constraints:** `uq_location_code (tenant_id, warehouse_id, code)`; `uq_location_tenant_id (tenant_id, id)`; `uq_location_scope_id (tenant_id, property_id, id)`; `ck_location_status`.
**Indexes:** primary key; `ix_location_warehouse (tenant_id, warehouse_id)`; `ix_location_code (tenant_id, warehouse_id, code)`.
**Relationships:** N:1 warehouse; 1:N movements; 1:N balances.
**Business rules:** Location is the finest storage placement. A location cannot belong to a warehouse in another property; the composite FK enforces this.

---

## 7. `inventory.batch`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `batch_number` | `varchar(80)` | Yes | Unique within item |
| `received_at` | `timestamptz` | No | — |
| `expiry_date` | `date` | No | — |
| `supplier_id` | `uuid` | No | Tenant-aware FK confirmed by DB-09 → `procurement.supplier.id` |
| `status` | `varchar(20)` | Yes | `active`, `expired`, `used` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`.
**Constraints:** `uq_batch_number (tenant_id, item_id, batch_number)`; `uq_batch_tenant_id (tenant_id, id)` for composite FKs; `uq_batch_scope_id (tenant_id, property_id, id)`; `ck_batch_status`.
**Indexes:** primary key; `ix_batch_item (tenant_id, item_id)`; `ix_batch_expiry (tenant_id, expiry_date)`; `ix_batch_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 item; N:1 optional supplier; 1:N movements; 1:N balances; 1:N cost layers.
**Business rules:** Batches are required when `item.is_batch_tracked`; expiry requires `item.is_expiry_tracked`. When `item.property_id` is not null it must equal `batch.property_id`; tenant-wide items may be batched in any property. This property match is enforced by trigger/application policy because the parent `property_id` may be null. Batch identity is recorded by number, not QR/RFID. Supplier linkage is resolved by DB-09; the native laundry provider with this optional link is defined by DB-10 under R-22.

---

## 8. `inventory.stock_movement`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `idempotency_key` | `varchar(120)` | Yes | Unique per source module; blocks duplicate event posting |
| `movement_type` | `varchar(30)` | Yes | `receipt`, `issue`, `transfer_out`, `transfer_in`, `adjustment`, `count_adjustment`, `consumption`, `reversal` |
| `source_module` | `varchar(40)` | Yes | `procurement`, `restaurant`, `laundry`, `inventory`, `manual`, `other` |
| `source_id` | `uuid` | No | Aggregate id in owning module; API/event link, not a DB FK |
| `source_event_id` | `uuid` | No | Outbox event id |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `location_id` | `uuid` | No | FK → `inventory.location.id` |
| `batch_id` | `uuid` | No | FK → `inventory.batch.id` |
| `uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | Signed: `+` increases stock, `-` decreases stock |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency; cost snapshot |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * unit_cost` |
| `transfer_group_id` | `uuid` | No | Links `transfer_out` to `transfer_in` |
| `reversal_of_movement_id` | `uuid` | No | Self FK for correction movements |
| `movement_date` | `date` | Yes | Business date |
| `posted_at` | `timestamptz` | Yes | — |
| `correlation_id` | `uuid` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, reversal_of_movement_id) → inventory.stock_movement(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_stock_movement_idempotency (tenant_id, source_module, idempotency_key)`; `uq_stock_movement_tenant_id (tenant_id, id)` for composite FKs; `uq_stock_movement_scope_id (tenant_id, property_id, id)`; `ck_movement_quantity (quantity <> 0)`; `ck_movement_cost (unit_cost >= 0)`; `ck_movement_balance_effect ((movement_type IN ('receipt','transfer_in') AND quantity > 0) OR (movement_type IN ('issue','transfer_out','consumption') AND quantity < 0) OR movement_type IN ('adjustment','count_adjustment','reversal'))`; `ck_movement_no_self_reversal (reversal_of_movement_id <> id)`.
**Indexes:** primary key; `ix_movement_item_date (tenant_id, item_id, movement_date DESC)`; `ix_movement_warehouse_date (tenant_id, warehouse_id, movement_date DESC)`; `ix_movement_batch (tenant_id, batch_id)`; `ix_movement_source (tenant_id, source_module, source_id)`; `ix_movement_transfer (tenant_id, transfer_group_id)`.
**Relationships:** N:1 item, warehouse, optional location/batch/UOM, optional reversed movement; 1:N cost layers; 1:1 optional balance update.
**Business rules:** Posted movements are immutable by trigger plus application policy; corrections create `reversal` or `adjustment` movements (BR-INV-03, DB-00 §7). A transfer writes two linked movements with the same `transfer_group_id`. Restaurant consumption and laundry movements arrive through approved interfaces; no direct cross-module writes. `unit_cost` for outbound movements is the valuation snapshot at posting time; weighted-average is used in v1 (R-04).

---

## 9. `inventory.stock_balance`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `location_id` | `uuid` | No | — |
| `batch_id` | `uuid` | No | — |
| `quantity` | `numeric(18,4)` | Yes | Current on-hand quantity |
| `average_cost` | `numeric(18,4)` | Yes | Weighted-average cost snapshot |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * average_cost` |
| `last_movement_id` | `uuid` | No | Last applied `stock_movement.id` |
| `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, last_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** expression unique `uq_stock_balance (tenant_id, item_id, warehouse_id, COALESCE(location_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(batch_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_balance_cost (average_cost >= 0)`.
**Indexes:** primary key; `ix_balance_item (tenant_id, item_id)`; `ix_balance_warehouse (tenant_id, warehouse_id)`; `ix_balance_batch (tenant_id, batch_id)`.
**Relationships:** N:1 item, warehouse, optional location/batch, last movement.
**Business rules:** Reconcilable projection of posted movements (BR-INV-04). When `item.property_id` is not null it must equal `stock_balance.property_id`; tenant-wide items may hold stock in multiple properties. Updated in the same transaction as `stock_movement`; direct application edits are forbidden. Reconciliation compares `SUM(quantity)` and `SUM(total_cost)` by scope against this table. `average_cost` is the weighted-average valuation in v1; a FIFO migration can add layer-based valuation without changing the movement ledger (R-04).

---

## 10. `inventory.cost_layer`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `item_id` | `uuid` | Yes | — |
| `warehouse_id` | `uuid` | Yes | — |
| `batch_id` | `uuid` | No | — |
| `receipt_movement_id` | `uuid` | Yes | FK → `inventory.stock_movement.id` |
| `received_at` | `timestamptz` | Yes | — |
| `quantity_opening` | `numeric(18,4)` | Yes | — |
| `quantity_remaining` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `open`, `exhausted`, `reversed` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, receipt_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_cost_layer_receipt (tenant_id, receipt_movement_id)`; `uq_cost_layer_tenant_id (tenant_id, id)`; `ck_cost_layer_quantity (quantity_opening > 0 AND quantity_remaining >= 0 AND quantity_remaining <= quantity_opening)`; `ck_cost_layer_cost (unit_cost >= 0)`.
**Indexes:** primary key; `ix_cost_layer_item (tenant_id, item_id, received_at)`; `ix_cost_layer_warehouse (tenant_id, warehouse_id)`; `ix_cost_layer_status (tenant_id, status)`.
**Relationships:** N:1 item, warehouse, optional batch, receipt movement.
**Business rules:** Future-proofing for FIFO (R-04). When `item.property_id` is not null it must equal `cost_layer.property_id`; tenant-wide items may have layers in multiple properties. Layers may be created for receipts in v1 for traceability, but outbound valuation uses weighted-average until FIFO is explicitly enabled. Layer consumption is derived from posted movements; no direct edits. A reversed receipt marks its layer `reversed`.

---

## 11. `inventory.stock_count`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `count_number` | `varchar(40)` | Yes | Unique within warehouse |
| `counted_at` | `timestamptz` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `cancelled` |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_stock_count_number (tenant_id, warehouse_id, count_number)`; `uq_stock_count_scope_id (tenant_id, property_id, id)`; `ck_stock_count_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_stock_count_status`.
**Indexes:** primary key; `ix_stock_count_warehouse (tenant_id, warehouse_id, counted_at DESC)`; `ix_stock_count_status (tenant_id, status)`.
**Relationships:** N:1 warehouse; 1:N count lines.
**Business rules:** A draft count can be edited. Posting creates `count_adjustment` stock movements for every non-zero variance and makes the count immutable. Cancellation creates no movements. No QR/RFID scan is implied.

---

## 12. `inventory.stock_count_line`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `stock_count_id` | `uuid` | Yes | FK → `inventory.stock_count.id` |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `location_id` | `uuid` | No | — |
| `batch_id` | `uuid` | No | — |
| `counted_quantity` | `numeric(18,4)` | Yes | — |
| `system_quantity` | `numeric(18,4)` | Yes | Snapshot at count time |
| `variance_quantity` | `numeric(18,4)` | Yes | `counted_quantity - system_quantity` |
| `unit_cost` | `numeric(18,4)` | Yes | Valuation snapshot |
| `adjustment_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, stock_count_id) → inventory.stock_count(tenant_id, property_id, id)`; `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, adjustment_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** expression unique `uq_stock_count_line (tenant_id, stock_count_id, item_id, COALESCE(location_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(batch_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_count_line_quantity (counted_quantity >= 0 AND system_quantity >= 0 AND unit_cost >= 0)`.
**Indexes:** primary key; `ix_count_line_count (tenant_id, stock_count_id)`; `ix_count_line_item (tenant_id, item_id)`; `ix_count_line_variance (tenant_id, variance_quantity)`.
**Relationships:** N:1 count, item, optional location/batch, adjustment movement.
**Business rules:** `system_quantity` is snapshotted when the line is added. When `item.property_id` is not null it must equal `stock_count_line.property_id`; tenant-wide items may be counted in multiple properties. Posting creates one `count_adjustment` movement per non-zero `variance_quantity`; the movement id is stored here. Lines become immutable once the count is posted.

---

## 13. `inventory.reorder_rule`

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_reorder_quantities (reorder_level >= 0 AND reorder_quantity > 0)`; `ck_reorder_status`.
**Indexes:** primary key; `ix_reorder_item (tenant_id, item_id, status)`; `ix_reorder_warehouse (tenant_id, warehouse_id)`; `ix_reorder_property (tenant_id, property_id)`.
**Relationships:** N:1 item, optional property/warehouse.
**Business rules:** A background job compares `stock_balance.quantity` to `reorder_level` and emits a notification event. This table does not create purchase orders; Procurement owns that decision (BR-INT-02). If both item and rule define a level, the rule's level wins.

---

## 14. Review checklist for C08

- [x] Supports categories, configurable items, UOM conversions, warehouses, locations and batches (BR-INV-01/02).
- [x] Linen is a supported configurable category; explicit condition tracking is resolved by R-21 and owned by DB-10 (not an Inventory category field).
- [x] Posted stock movements are immutable; corrections use `reversal` or `adjustment` movements (BR-INV-03).
- [x] `stock_balance` is reconcilable to the movement ledger (BR-INV-04).
- [x] Weighted-average costing is the v1 valuation path; `cost_layer` leaves room for FIFO without rewriting the ledger (R-04).
- [x] Batch expiry, stock counts and low-stock rules covered (BR-INV-01/06).
- [x] Resolves deferred FKs from DB-06 and DB-07: `inventory.item`, `inventory.uom` (DB-06/DB-07) and `inventory.stock_movement` (DB-06).
- [x] Property-specific and tenant-wide items are both supported; child stock tables enforce property match by trigger where nullable `item.property_id` prevents a composite FK.
- [x] Cross-module movements use approved interfaces and idempotency keys; no direct writes from Restaurant, Procurement or Laundry.
- [x] Single tenant currency; no FX tables or per-row currency (R-07).
- [x] No QR/RFID, hardcoded valuation rule or laundry platform integration.
- [x] Tenant-aware FK to `procurement.supplier` confirmed by DB-09.
- [ ] Entity names approved before C08 ERD is drawn.
