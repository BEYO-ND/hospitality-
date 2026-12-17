# `inventory.item`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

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

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, category_id) → inventory.category(tenant_id, id)`; `(tenant_id, base_uom_id) → inventory.uom(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_item_code (tenant_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), code)`; `uq_item_tenant_id (tenant_id, id)` for composite FKs; `uq_item_scope_id (tenant_id, property_id, id)`; `ck_item_valuation_method`; `ck_item_tracking (is_expiry_tracked = false OR is_batch_tracked = true)`; `ck_item_costs (standard_cost IS NULL OR standard_cost >= 0)`.
**Indexes:** primary key; `ix_item_category (tenant_id, category_id)`; `ix_item_property (tenant_id, property_id)`; `ix_item_code (tenant_id, code)`.
**Relationships:** N:1 optional property, category, base UOM; 1:N batches, movements, balances, reorder rules.
**Business rules:** Resolves deferred FKs from DB-06/DB-07. A property-specific item never shares its code with another item in the same property; a tenant-wide item code is unique across the tenant. A property-specific item is usable only in that property; a tenant-wide item is usable in any property. Child stock tables enforce this with a property-match trigger because `property_id` may be null here. `valuation_method = 'fifo'` is reserved but not enabled in v1 (R-04). Single tenant currency: `standard_cost` has no currency column (R-07). Expiry tracking requires batch tracking.
