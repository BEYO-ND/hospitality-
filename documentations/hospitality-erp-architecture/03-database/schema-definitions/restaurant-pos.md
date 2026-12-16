# Logical Model — Restaurant and POS Core (C06)

**Document ID:** DB-06
**Status:** Logical model for review. ERD C06 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This group owns outlets, menus, items, prices, orders, order lines, discounts, kitchen tickets, ingredient consumption, waste, payments and folio-charge requests. Meal-package revision and recipe version FKs are reserved here only through nullable FKs and are specified in DB-07; A-05 was resolved as R-20: version history is kept while the current package remains editable in place. Finance journals and inventory stock movements stay in their owning schemas. No QR/RFID, external delivery platform or payment gateway is introduced.

---

## 1. `restaurant.order_status` — global lookup

**Owner:** E Restaurant and POS · **Tenant-owned:** No · **PK:** `code varchar(30)`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `open`, `submitted`, `in_kitchen`, `ready`, `completed`, `cancelled`, `voided` |
| `name` | `varchar(80)` | Yes | — |
| `is_terminal` | `boolean` | Yes | true for `completed`, `cancelled`, `voided` |
| `requires_kitchen` | `boolean` | Yes | true for `submitted`, `in_kitchen` |
| `sort_order` | `integer` | Yes | — |

**FKs:** none.
**Constraints:** primary key `code`; `ck_order_status_flags ((code IN ('completed','cancelled','voided')) = is_terminal)`.
**Indexes:** primary key.
**Relationships:** 1:N sales orders.
**Business rules:** Status codes are stable lookup values, not a PostgreSQL enum type. `completed` emits the billable `restaurant.order.completed` event (R-14); `cancelled` and `voided` do not.

---

## 2. `restaurant.outlet`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_outlet_code (tenant_id, property_id, code)`; `uq_outlet_tenant_id (tenant_id, id)`; `uq_outlet_scope_id (tenant_id, property_id, id)`; `ck_outlet_type`; `ck_outlet_status`.
**Indexes:** primary key; `ix_outlet_property (tenant_id, property_id)`; `ix_outlet_code (tenant_id, property_id, code)`; `ix_outlet_department (tenant_id, department_id)`.
**Relationships:** N:1 property, optional department; 1:N menus, menu items, sales orders, waste records.
**Business rules:** An outlet is the POS/service boundary inside a property. It inherits tenant currency and timezone (R-07, R-15). A room-service outlet still uses the same model; folio charging is governed by DB-05 authorization, not by outlet type alone.

---

## 3. `restaurant.menu`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | Yes | FK → `restaurant.outlet.id` |
| `code` | `varchar(40)` | Yes | Unique within outlet |
| `name` | `varchar(120)` | Yes | — |
| `menu_type` | `varchar(30)` | Yes | `food`, `beverage`, `room_service`, `banquet`, `other` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_menu_code (tenant_id, outlet_id, code, effective_from)`; `uq_menu_tenant_id (tenant_id, id)`; `ck_menu_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_menu_status`.
**Indexes:** primary key; `ix_menu_outlet (tenant_id, outlet_id)`; `ix_menu_effective (tenant_id, property_id, effective_from, effective_to)`.
**Relationships:** N:1 outlet; 1:N sections; 1:N item prices.
**Business rules:** Menus are effective-dated. An `active` menu with past `effective_to` is treated as inactive by application logic; historical orders do not depend on the menu row remaining active because prices are snapshotted on the order line.

---

## 4. `restaurant.menu_section`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `menu_id` | `uuid` | Yes | FK → `restaurant.menu.id` |
| `code` | `varchar(40)` | Yes | Unique within menu |
| `name` | `varchar(120)` | Yes | e.g. `Starters`, `Mains` |
| `sort_order` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, menu_id) → restaurant.menu(tenant_id, id)`.
**Constraints:** `uq_menu_section_code (tenant_id, menu_id, code)`; `uq_menu_section_tenant_id (tenant_id, id)`; `ck_menu_section_status`.
**Indexes:** primary key; `ix_menu_section_menu (tenant_id, menu_id, sort_order)`.
**Relationships:** N:1 menu; 1:N section items.
**Business rules:** Sections organize menu presentation only. They carry no price; prices live in `restaurant.menu_item_price`.

---

## 5. `restaurant.menu_item`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_menu_item_code (tenant_id, outlet_id, code)`; `uq_menu_item_tenant_id (tenant_id, id)`; `ck_menu_item_status`.
**Indexes:** primary key; `ix_menu_item_outlet (tenant_id, outlet_id)`; `ix_menu_item_inventory (tenant_id, inventory_item_id)`; `ix_menu_item_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 outlet; N:1 optional inventory item/tax code; 1:N prices; 1:N section links; 1:N order lines.
**Business rules:** A menu item is a master record; its current price is not stored here. Inventory linkage is optional and owned by Inventory. Tax code provides a default only; the applied rate is snapshotted on the order line (R-09).

---

## 6. `restaurant.menu_item_price`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | Yes | — |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `menu_id` | `uuid` | No | Null = outlet-wide default price |
| `amount` | `numeric(18,4)` | Yes | Tenant currency (R-07) |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, menu_id) → restaurant.menu(tenant_id, id)`.
**Constraints:** `uq_menu_item_price_scope` expression unique index on `(tenant_id, menu_item_id, COALESCE(menu_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `ck_item_price_amount (amount >= 0)`; `ck_item_price_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_item_price_item (tenant_id, menu_item_id, effective_from)`; `ix_item_price_menu (tenant_id, menu_id)`.
**Relationships:** N:1 item, optional menu, outlet.
**Business rules:** Prices are effective-dated, never overwritten. Lookup order is menu-specific active price first, then outlet-wide default. Later price edits do not rewrite existing order lines (BR-RES-06).

---

## 7. `restaurant.menu_section_item`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `menu_section_id` | `uuid` | Yes | FK → `restaurant.menu_section.id` |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `sort_order` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, menu_section_id) → restaurant.menu_section(tenant_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`.
**Constraints:** `uq_section_item (tenant_id, menu_section_id, menu_item_id)`; `ck_section_item_status`.
**Indexes:** primary key; `ix_section_item_section (tenant_id, menu_section_id, sort_order)`; `ix_section_item_item (tenant_id, menu_item_id)`.
**Relationships:** N:1 section; N:1 item.
**Business rules:** This is a presentation link. Removing an item from a section does not disable the item or affect historical orders.

---

## 8. `restaurant.sales_order`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | Yes | FK → `restaurant.outlet.id` |
| `order_number` | `varchar(40)` | Yes | Unique within outlet |
| `order_type` | `varchar(30)` | Yes | `dine_in`, `takeaway`, `delivery`, `room_service`, `banquet`, `event`, `other` |
| `customer_type` | `varchar(30)` | Yes | `hotel_guest`, `external_customer` |
| `source` | `varchar(30)` | Yes | `pos`, `manual`, `folio_charge`, `other` |
| `guest_profile_id` | `uuid` | No | Deferred/snapshot FK → `guests.guest_profile.id` |
| `reservation_id` | `uuid` | No | Deferred/snapshot FK → `pms.reservation.id` |
| `folio_id` | `uuid` | No | FK → `guests.folio.id` for authorized folio charging |
| `status_code` | `varchar(30)` | Yes | FK → `restaurant.order_status.code` |
| `table_reference` | `varchar(40)` | No | Internal table/banquet reference; no QR tag |
| `ordered_at` | `timestamptz` | Yes | — |
| `completed_at` | `timestamptz` | No | — |
| `cancelled_at` | `timestamptz` | No | — |
| `subtotal_amount` | `numeric(18,4)` | Yes | Default `0`; snapshot at completion |
| `discount_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0` |
| `service_charge_amount` | `numeric(18,4)` | Yes | Default `0` |
| `total_amount` | `numeric(18,4)` | Yes | Snapshot at completion |
| `correlation_id` | `uuid` | No | Links outbox events |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `status_code → restaurant.order_status(code)`; `created_by → identity.user(id)`.
**Constraints:** `uq_sales_order_number (tenant_id, outlet_id, order_number)`; `uq_sales_order_tenant_id (tenant_id, id)`; `ck_sales_order_amounts (subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`; `ck_sales_order_completion (status_code <> 'completed' OR completed_at IS NOT NULL)`; `ck_sales_order_cancel (status_code NOT IN ('cancelled','voided') OR cancelled_at IS NOT NULL)`.
**Indexes:** primary key; `ix_sales_order_outlet (tenant_id, outlet_id, ordered_at DESC)`; `ix_sales_order_guest (tenant_id, guest_profile_id)`; `ix_sales_order_folio (tenant_id, folio_id)`; `ix_sales_order_status (tenant_id, status_code, ordered_at)`.
**Relationships:** N:1 outlet, optional guest/reservation/folio, status; 1:N lines, discounts, tickets, payments, folio-charge requests.
**Business rules:** Covers hotel-guest sales, walk-in/external-customer sales, takeaway, delivery, room service and events (BR-RES-01). `delivery` is an order type only; no third-party delivery integration is included. Amounts are snapshots and always in the tenant currency (R-07). Payment status is derived from `restaurant.payment`, not stored. On `completed`, an outbox event `restaurant.order.completed` is emitted for the R-14 usage metric.

---

## 9. `restaurant.order_line`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, meal_package_revision_id) → restaurant.meal_package_revision(tenant_id, id)`; `(tenant_id, recipe_version_id) → restaurant.recipe_version(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_order_line_idempotency (tenant_id, sales_order_id, idempotency_key)`; `uq_order_line_no (tenant_id, sales_order_id, line_no)`; `uq_order_line_tenant_id (tenant_id, id)`; `uq_order_line_scope_id (tenant_id, property_id, id)`; `ck_order_line_amounts (quantity > 0 AND unit_price >= 0 AND discount_amount >= 0 AND tax_amount >= 0)`; `ck_order_line_status`.
**Indexes:** primary key; `ix_order_line_order (tenant_id, sales_order_id, line_no)`; `ix_order_line_item (tenant_id, menu_item_id)`; `ix_order_line_package (tenant_id, meal_package_revision_id)`; `ix_order_line_recipe (tenant_id, recipe_version_id)`.
**Relationships:** N:1 sales order, optional item/package version/recipe version/tax code; 1:N tax lines, discounts, ticket lines, ingredient consumption.
**Business rules:** All prices, discounts, taxes and version references are snapshotted exactly as ordered (BR-RES-06). The package-revision/recipe-version FKs are resolved by DB-07; R-20 keeps the current package editable while preserving revision history. Cancelled lines are not deleted. Duplicate POS/event delivery is blocked by `idempotency_key`.

---

## 10. `restaurant.order_line_tax`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `order_line_id` | `uuid` | Yes | FK → `restaurant.order_line.id` |
| `tax_code_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `calculation_order` | `integer` | Yes | Supports compound rules (R-09) |
| `tax_rate` | `numeric(12,6)` | Yes | Snapshot |
| `tax_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_order_line_tax (tenant_id, order_line_id, tax_code_id, calculation_order)`; `ck_order_line_tax_amount (tax_rate >= 0 AND tax_amount >= 0)`.
**Indexes:** primary key; `ix_order_line_tax_line (tenant_id, order_line_id, calculation_order)`; `ix_order_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 order line; N:1 tax code.
**Business rules:** One row per tax component. Sum of `tax_amount` must equal `order_line.tax_amount`; enforced on write. Rows are immutable; no seeded jurisdictions or hardcoded rates (R-09).

---

## 11. `restaurant.order_discount`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `order_line_id` | `uuid` | No | Null = order-level discount |
| `code` | `varchar(60)` | No | Tenant-defined promotion code; no hardcoded campaign |
| `discount_type` | `varchar(20)` | Yes | `percentage`, `fixed` |
| `rate` | `numeric(12,6)` | No | Required when `percentage` |
| `amount` | `numeric(18,4)` | Yes | Resolved discount in tenant currency |
| `reason` | `varchar(160)` | No | — |
| `applied_by` | `uuid` | Yes | FK → `identity.user.id` |
| `applied_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`; `applied_by → identity.user(id)`.
**Constraints:** `ck_discount_type`; `ck_discount_value ((discount_type = 'percentage' AND rate IS NOT NULL AND rate >= 0) OR (discount_type = 'fixed' AND amount >= 0))`; `ck_discount_amount (amount >= 0)`.
**Indexes:** primary key; `ix_order_discount_order (tenant_id, sales_order_id)`; `ix_order_discount_line (tenant_id, order_line_id)`; `ix_order_discount_code (tenant_id, code)`.
**Relationships:** N:1 sales order; N:1 optional order line; N:1 applying user.
**Business rules:** Discounts are recorded as they were applied. Sum of resolved `amount` values must reconcile to order/line totals. Removing a discount is a new reversing adjustment, not a delete. Promotion codes are tenant data, not seeded business rules.

---

## 12. `restaurant.kitchen_ticket`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `ticket_number` | `varchar(40)` | Yes | Unique within property |
| `station` | `varchar(40)` | Yes | `kitchen`, `bar`, `grill`, `cold`, `other` |
| `status` | `varchar(20)` | Yes | `pending`, `in_progress`, `ready`, `cancelled` |
| `printed_at` | `timestamptz` | No | — |
| `started_at` | `timestamptz` | No | — |
| `completed_at` | `timestamptz` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`.
**Constraints:** `uq_kitchen_ticket_number (tenant_id, property_id, ticket_number)`; `uq_kitchen_ticket_tenant_id (tenant_id, id)`; `ck_kitchen_ticket_status`; `ck_kitchen_ticket_dates (completed_at IS NULL OR completed_at >= COALESCE(started_at, printed_at))`.
**Indexes:** primary key; `ix_kitchen_ticket_order (tenant_id, sales_order_id)`; `ix_kitchen_ticket_station_status (tenant_id, station, status, created_at)`.
**Relationships:** N:1 sales order; 1:N ticket lines.
**Business rules:** A ticket is a kitchen instruction derived from an order, not a second sales record. It carries no price or payment. One order may produce multiple station tickets.

---

## 13. `restaurant.kitchen_ticket_line`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `kitchen_ticket_id` | `uuid` | Yes | FK → `restaurant.kitchen_ticket.id` |
| `order_line_id` | `uuid` | Yes | FK → `restaurant.order_line.id` |
| `quantity` | `numeric(18,4)` | Yes | Requested quantity |
| `prepared_quantity` | `numeric(18,4)` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `pending`, `prepared`, `cancelled` |
| `prepared_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, kitchen_ticket_id) → restaurant.kitchen_ticket(tenant_id, property_id, id)`; `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`.
**Constraints:** `uq_ticket_line (tenant_id, kitchen_ticket_id, order_line_id)`; `ck_ticket_line_quantity (quantity > 0 AND prepared_quantity >= 0 AND prepared_quantity <= quantity)`; `ck_ticket_line_status`.
**Indexes:** primary key; `ix_ticket_line_ticket (tenant_id, kitchen_ticket_id, status)`; `ix_ticket_line_order_line (tenant_id, order_line_id)`.
**Relationships:** N:1 ticket; N:1 order line.
**Business rules:** Supports partial preparation through `prepared_quantity`. Cancelling a ticket line does not cancel the sales line; the sales order remains the financial record. No QR/RFID scan is used.

---

## 14. `restaurant.ingredient_consumption`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `order_line_id` | `uuid` | Yes | FK → `restaurant.order_line.id` |
| `recipe_version_id` | `uuid` | No | Deferred FK → `restaurant.recipe_version.id` (DB-07) |
| `inventory_item_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.item.id` |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `stock_movement_id` | `uuid` | No | Tenant-aware FK confirmed by DB-08 → `inventory.stock_movement.id` |
| `status` | `varchar(20)` | Yes | `planned`, `consumed`, `reversed` |
| `correlation_id` | `uuid` | No | Links consumption event to stock movement |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`; `(tenant_id, recipe_version_id) → restaurant.recipe_version(tenant_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `ck_ingredient_consumption_quantity (quantity > 0 AND unit_cost >= 0)`; `ck_ingredient_consumption_status`.
**Indexes:** primary key; `ix_ingredient_consumption_order_line (tenant_id, order_line_id)`; `ix_ingredient_consumption_item (tenant_id, inventory_item_id)`; `ix_ingredient_consumption_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 order line, optional recipe version, inventory item, UOM, stock movement.
**Business rules:** Implements food stock consumption from BR-RES-03. Restaurant records the planned/consumed fact; Inventory owns the immutable stock movement. A reversal creates a new row with `status = 'reversed'`; no update to posted consumption. Unit cost is snapshotted for food-cost reporting; valuation remains in Inventory (R-04).

---

## 15. `restaurant.waste_record`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | Yes | FK → `restaurant.outlet.id` |
| `inventory_item_id` | `uuid` | No | Tenant-aware FK confirmed by DB-08 → `inventory.item.id` |
| `menu_item_id` | `uuid` | No | FK → `restaurant.menu_item.id` |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `reason` | `varchar(40)` | Yes | `spoilage`, `prep_error`, `expired`, `other` |
| `occurred_at` | `timestamptz` | Yes | — |
| `stock_movement_id` | `uuid` | No | Tenant-aware FK confirmed by DB-08 → `inventory.stock_movement.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_waste_quantity (quantity > 0 AND unit_cost >= 0)`; `ck_waste_reason`.
**Indexes:** primary key; `ix_waste_outlet (tenant_id, outlet_id, occurred_at DESC)`; `ix_waste_item (tenant_id, inventory_item_id)`; `ix_waste_reason (tenant_id, reason, occurred_at)`.
**Relationships:** N:1 outlet, optional inventory item/menu item, UOM, stock movement, creating user.
**Business rules:** Food waste from BR-RES-03 is recorded here; Inventory owns the corresponding stock movement. `unit_cost` is a snapshot for reporting, not a valuation recalculation. Waste is not a sale and emits no R-14 usage event.

---

## 16. `restaurant.payment`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `idempotency_key` | `varchar(120)` | Yes | Unique per order; prevents duplicate receipts |
| `method` | `varchar(30)` | Yes | `cash`, `card`, `bank_transfer`, `folio_charge`, `other` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `paid_at` | `timestamptz` | Yes | — |
| `reference` | `varchar(120)` | No | Internal receipt reference |
| `folio_payment_id` | `uuid` | No | Tenant-aware FK confirmed by DB-05 → `guests.folio_payment.id` when `folio_charge` |
| `status` | `varchar(20)` | Yes | `captured`, `voided`, `refunded` |
| `finance_reference` | `varchar(120)` | No | Set by Finance interface |
| `correlation_id` | `uuid` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, folio_payment_id) → guests.folio_payment(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_restaurant_payment_idempotency (tenant_id, sales_order_id, idempotency_key)`; `ck_restaurant_payment_amount (amount > 0)`; `ck_folio_payment_method (method <> 'folio_charge' OR folio_payment_id IS NOT NULL)`; `ck_restaurant_payment_status`.
**Indexes:** primary key; `ix_restaurant_payment_order (tenant_id, sales_order_id, paid_at DESC)`; `ix_restaurant_payment_folio (tenant_id, folio_payment_id)`; `ix_restaurant_payment_status (tenant_id, status)`.
**Relationships:** N:1 sales order; N:1 optional folio payment.
**Business rules:** External customers may pay directly without a hotel reservation (BR-RES-05). For `folio_charge`, the DB-05 authorization and folio-charge request must already be successful; Restaurant never writes to `guests` directly. Card details are not stored. No external payment gateway is integrated in this blueprint.

---

## 17. `restaurant.folio_charge_request`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `guest_profile_id` | `uuid` | Yes | FK → `guests.guest_profile.id` |
| `idempotency_key` | `varchar(120)` | Yes | Used by PMS consumer to deduplicate folio lines |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `pending`, `posted`, `rejected`, `reversed` |
| `event_id` | `uuid` | No | Outbox event that carried the request |
| `posted_at` | `timestamptz` | No | — |
| `failure_reason` | `varchar(255)` | No | — |
| `correlation_id` | `uuid` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`.
**Constraints:** `uq_folio_charge_request (tenant_id, sales_order_id, folio_id, idempotency_key)`; `ck_folio_charge_amount (amount > 0)`; `ck_folio_charge_status`.
**Indexes:** primary key; `ix_folio_charge_order (tenant_id, sales_order_id)`; `ix_folio_charge_folio (tenant_id, folio_id)`; `ix_folio_charge_status (tenant_id, status, created_at)`.
**Relationships:** N:1 sales order, folio, guest profile.
**Business rules:** Implements BR-RES-04 through an API/event link, not a cross-schema write. PMS validates the matching `guests.folio_authorization` before posting; the consumer uses `idempotency_key` so duplicate events cannot double-charge the folio. Failed requests move to retry/dead-letter handling, and a reversal creates a new request rather than editing this row.

---

## 18. Review checklist for C06

- [x] Covers hotel-guest, walk-in/external, takeaway, delivery, room-service, banquet and event sales (BR-RES-01).
- [x] Effective-dated menu prices and snapshotted order lines preserve historical prices, discounts and taxes (BR-RES-06).
- [x] Meal-package revision and recipe version FKs confirmed by DB-07; A-05 resolved as R-20.
- [x] Compound tax components preserved in `order_line_tax`; no hardcoded rates or jurisdictions (R-09).
- [x] Kitchen tickets derived from orders; no QR/RFID scan used.
- [x] Ingredient consumption and waste records route stock effects to Inventory through approved interfaces (BR-RES-03).
- [x] Folio charging uses authorized request/events and idempotency; Restaurant never writes to `guests` directly (BR-RES-04).
- [x] External-customer direct payment supported without a reservation (BR-RES-05).
- [x] `restaurant.order.completed` mapped to the R-14 usage event.
- [x] Single tenant currency; no FX tables, per-row currency, external delivery platform or payment gateway (R-07).
- [x] Tenant-aware FKs to `inventory.item`, `inventory.uom` and `inventory.stock_movement` confirmed by DB-08.
- [x] Tenant-aware FK to `guests.folio_payment` confirmed by DB-05 (`03-database/schema-definitions/guests-folios.md`).
- [x] Tenant-aware FK to `finance.tax_code` confirmed by DB-11 (`03-database/schema-definitions/finance.md`).
- [x] Tenant-aware FKs to `restaurant.meal_package_revision` and `restaurant.recipe_version` confirmed by DB-07.
- [ ] Entity names approved before C06 ERD is drawn.
