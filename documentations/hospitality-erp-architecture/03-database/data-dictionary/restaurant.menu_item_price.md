# `restaurant.menu_item_price`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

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

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, menu_id) → restaurant.menu(tenant_id, id)`.
**Constraints:** `uq_menu_item_price_scope` expression unique index on `(tenant_id, menu_item_id, COALESCE(menu_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `ck_item_price_amount (amount >= 0)`; `ck_item_price_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_item_price_item (tenant_id, menu_item_id, effective_from)`; `ix_item_price_menu (tenant_id, menu_id)`.
**Relationships:** N:1 item, optional menu, outlet.
**Business rules:** Prices are effective-dated, never overwritten. Lookup order is menu-specific active price first, then outlet-wide default. Later price edits do not rewrite existing order lines (BR-RES-06).
