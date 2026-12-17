# `restaurant.menu_section`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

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

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, menu_id) → restaurant.menu(tenant_id, id)`.
**Constraints:** `uq_menu_section_code (tenant_id, menu_id, code)`; `uq_menu_section_tenant_id (tenant_id, id)`; `ck_menu_section_status`.
**Indexes:** primary key; `ix_menu_section_menu (tenant_id, menu_id, sort_order)`.
**Relationships:** N:1 menu; 1:N section items.
**Business rules:** Sections organize menu presentation only. They carry no price; prices live in `restaurant.menu_item_price`.
