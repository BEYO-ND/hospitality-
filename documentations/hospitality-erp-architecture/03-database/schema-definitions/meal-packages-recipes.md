# Logical Model — Meal Packages and Recipes (C07)

**Document ID:** DB-07
**Status:** Logical model for review. ERD C07 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Decision applied:** R-20 — **version history with editable current**. The current meal package is edited in place; each edit appends an immutable revision snapshot. Historical orders keep their own snapshots and may reference the revision current at ordering time. Recipe versions remain immutable per the controlled glossary.

---

## 1. `restaurant.meal_package`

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
| `status` | `varchar(20)` | Yes | `draft`, `active`, `inactive` |
| `current_price_amount` | `numeric(18,4)` | Yes | Editable in place; tenant currency |
| `current_revision_no` | `integer` | Yes | Default `0`; incremented on each edit |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `updated_by` | `uuid` | No | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `created_by`, `updated_by → identity.user(id)`.
**Constraints:** `uq_meal_package_code (tenant_id, outlet_id, code)`; `uq_meal_package_tenant_id (tenant_id, id)`; `uq_meal_package_scope_id (tenant_id, property_id, id)`; `ck_meal_package_price (current_price_amount >= 0)`; `ck_meal_package_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_meal_package_status`.
**Indexes:** primary key; `ix_meal_package_outlet (tenant_id, outlet_id)`; `ix_meal_package_code (tenant_id, outlet_id, code)`; `ix_meal_package_effective (tenant_id, effective_from, effective_to)`.
**Relationships:** N:1 outlet; N:1 optional tax code; 1:N revisions; 1:N current items.
**Business rules:** R-20 confirmed: this row is the editable current state. Every change to price, content or status appends a `meal_package_revision`; the current row is not replaced by a new package. Deleting a package is not allowed; set `status = 'inactive'`. No per-row currency column (R-07). Tax rate remains configurable (R-09).

---

## 2. `restaurant.meal_package_revision`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `meal_package_id` | `uuid` | Yes | FK → `restaurant.meal_package.id` |
| `revision_no` | `integer` | Yes | Monotonic per package |
| `code_snapshot` | `varchar(40)` | Yes | — |
| `name_snapshot` | `varchar(160)` | Yes | — |
| `description_snapshot` | `text` | No | — |
| `price_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `tax_code_id` | `uuid` | No | Snapshot FK confirmed by DB-11 → `finance.tax_code.id` |
| `status_snapshot` | `varchar(20)` | Yes | — |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `change_reason` | `varchar(160)` | No | — |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `changed_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, meal_package_id) → restaurant.meal_package(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `changed_by → identity.user(id)`.
**Constraints:** `uq_meal_package_revision (tenant_id, meal_package_id, revision_no)`; `uq_meal_package_revision_tenant_id (tenant_id, id)` for composite FKs; `uq_meal_package_revision_scope_id (tenant_id, property_id, id)`; `ck_meal_package_revision_price (price_amount >= 0)`; `ck_meal_package_revision_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_package_revision_package (tenant_id, meal_package_id, revision_no)`; `ix_package_revision_changed (tenant_id, changed_at DESC)`.
**Relationships:** N:1 meal package; 1:N revision items; 1:N order lines in DB-06.
**Business rules:** Append-only and immutable. Revision 1 is written when the package is created; every subsequent edit writes the next revision in the same transaction as the current-row update. An order line may reference the revision that was current when ordered, but the line's own snapshot remains authoritative (BR-RES-06). This is history, not an immutable-current-version scheme.

---

## 3. `restaurant.meal_package_item`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `meal_package_id` | `uuid` | Yes | FK → `restaurant.meal_package.id` |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `sort_order` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, meal_package_id) → restaurant.meal_package(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`.
**Constraints:** `uq_meal_package_item (tenant_id, meal_package_id, menu_item_id)`; `ck_meal_package_item_quantity (quantity > 0)`; `ck_meal_package_item_status`.
**Indexes:** primary key; `ix_package_item_package (tenant_id, meal_package_id, sort_order)`; `ix_package_item_menu_item (tenant_id, menu_item_id)`.
**Relationships:** N:1 meal package; N:1 menu item.
**Business rules:** This is the current editable composition. Adding, removing or changing an item appends a matching `meal_package_revision_item` set. Inactive items remain visible in revision history but are excluded from the current package.

---

## 4. `restaurant.meal_package_revision_item`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `meal_package_revision_id` | `uuid` | Yes | FK → `restaurant.meal_package_revision.id` |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_price_snapshot` | `numeric(18,4)` | Yes | Tenant currency at revision time |
| `sort_order` | `integer` | Yes | Default `0` |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, meal_package_revision_id) → restaurant.meal_package_revision(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`.
**Constraints:** `uq_package_revision_item (tenant_id, meal_package_revision_id, menu_item_id)`; `ck_package_revision_item (quantity > 0 AND unit_price_snapshot >= 0)`.
**Indexes:** primary key; `ix_package_revision_item_revision (tenant_id, meal_package_revision_id, sort_order)`; `ix_package_revision_item_menu_item (tenant_id, menu_item_id)`.
**Relationships:** N:1 revision; N:1 menu item.
**Business rules:** Immutable snapshot of package composition and component prices. Component price totals are for food-cost analysis; the package selling price is `meal_package_revision.price_amount`, which may differ because of bundle pricing.

---

## 5. `restaurant.recipe`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | No | Null = property-wide recipe |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(160)` | Yes | — |
| `current_version_no` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `updated_by` | `uuid` | No | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `created_by`, `updated_by → identity.user(id)`.
**Constraints:** `uq_recipe_code (tenant_id, property_id, code)`; `uq_recipe_tenant_id (tenant_id, id)`; `ck_recipe_status`.
**Indexes:** primary key; `ix_recipe_property (tenant_id, property_id)`; `ix_recipe_outlet (tenant_id, outlet_id)`; `ix_recipe_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property, optional outlet; 1:N recipe versions.
**Business rules:** The master row holds stable identity and current status only. Ingredient/yield changes create an immutable `recipe_version`; the current master is not the historical authority. This follows the glossary definition of recipe version.

---

## 6. `restaurant.recipe_version`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `recipe_id` | `uuid` | Yes | FK → `restaurant.recipe.id` |
| `version_no` | `integer` | Yes | Monotonic per recipe |
| `yield_quantity` | `numeric(18,4)` | Yes | — |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `instructions` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `expired` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, recipe_id) → restaurant.recipe(tenant_id, property_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_recipe_version (tenant_id, recipe_id, version_no)`; `uq_recipe_version_tenant_id (tenant_id, id)` for composite FKs; `uq_recipe_version_scope_id (tenant_id, property_id, id)`; `ck_recipe_version_yield (yield_quantity > 0)`; `ck_recipe_version_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_recipe_version_status`.
**Indexes:** primary key; `ix_recipe_version_recipe (tenant_id, recipe_id, version_no)`; `ix_recipe_version_effective (tenant_id, property_id, effective_from, effective_to)`.
**Relationships:** N:1 recipe; 1:N ingredients; 1:N menu-item links; 1:N order lines in DB-06.
**Business rules:** Immutable once created (glossary). An `active` or `expired` version cannot be edited. Overlapping active versions of the same recipe are rejected. Historical order lines reference the exact version used (BR-RES-06).

---

## 7. `restaurant.recipe_version_ingredient`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `recipe_version_id` | `uuid` | Yes | FK → `restaurant.recipe_version.id` |
| `inventory_item_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.item.id` |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | Quantity for the recipe yield |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `waste_factor` | `numeric(12,6)` | Yes | Default `0`; fraction, tenant-defined |
| `sort_order` | `integer` | Yes | Default `0` |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, recipe_version_id) → restaurant.recipe_version(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`.
**Constraints:** `uq_recipe_version_ingredient (tenant_id, recipe_version_id, inventory_item_id)`; `ck_recipe_ingredient_quantity (quantity > 0 AND unit_cost >= 0 AND waste_factor >= 0)`.
**Indexes:** primary key; `ix_recipe_ingredient_version (tenant_id, recipe_version_id, sort_order)`; `ix_recipe_ingredient_item (tenant_id, inventory_item_id)`.
**Relationships:** N:1 recipe version; N:1 inventory item/UOM.
**Business rules:** Immutable ingredient snapshot. `quantity` is for the full stated yield; DB-06 scales it when recording `ingredient_consumption`. `unit_cost` is a snapshot for food-cost reporting; Inventory remains the valuation authority (R-04).

---

## 8. `restaurant.menu_item_recipe`

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `recipe_version_id` | `uuid` | Yes | FK → `restaurant.recipe_version.id` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, recipe_version_id) → restaurant.recipe_version(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_menu_item_recipe (tenant_id, menu_item_id, recipe_version_id, effective_from)`; `ck_menu_item_recipe_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_menu_item_recipe_status`.
**Indexes:** primary key; `ix_menu_item_recipe_item (tenant_id, menu_item_id, effective_from)`; `ix_menu_item_recipe_version (tenant_id, recipe_version_id)`.
**Relationships:** N:1 menu item; N:1 recipe version.
**Business rules:** Resolves which immutable recipe version applies to a menu item on a given date. If multiple active rows match, the latest `effective_from` wins. An order line snapshots `recipe_version_id` at ordering time, so later link changes do not rewrite history.

---

## 9. Review checklist for C07

- [x] R-20 applied: current meal package editable in place; every change appends an immutable revision snapshot.
- [x] Historical orders preserve applied package price/content and may reference the revision current at ordering time (BR-RES-06).
- [x] Recipe versions are immutable and ingredient snapshots are append-only.
- [x] Menu-item-to-recipe version selection is effective-dated and snapshotted on order lines.
- [x] DB-06 package-revision and recipe-version FKs are confirmed by this model.
- [x] Single tenant currency; no FX tables or per-row currency (R-07).
- [x] Generic tax-code snapshot; no hardcoded rates or jurisdictions (R-09).
- [x] No QR/RFID, external platform integration or immutable-current-version scheme introduced.
- [x] Tenant-aware FKs to `inventory.item` and `inventory.uom` confirmed by DB-08.
- [x] Tenant-aware FK to `finance.tax_code` confirmed by DB-11 (`03-database/schema-definitions/finance.md`).
- [ ] Entity names approved before C07 ERD is drawn.
