# `restaurant.menu_section_item`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `menu_section_id` | `uuid` | Yes | FK → `restaurant.menu_section.id` |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `sort_order` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, menu_section_id) → restaurant.menu_section(tenant_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`.
**Constraints:** `uq_section_item (tenant_id, menu_section_id, menu_item_id)`; `ck_section_item_status`.
**Indexes:** primary key; `ix_section_item_section (tenant_id, menu_section_id, sort_order)`; `ix_section_item_item (tenant_id, menu_item_id)`.
**Relationships:** N:1 section; N:1 item.
**Business rules:** This is a presentation link. Removing an item from a section does not disable the item or affect historical orders.
