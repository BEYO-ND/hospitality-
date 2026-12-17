# `restaurant.menu`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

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

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_menu_code (tenant_id, outlet_id, code, effective_from)`; `uq_menu_tenant_id (tenant_id, id)`; `ck_menu_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_menu_status`.
**Indexes:** primary key; `ix_menu_outlet (tenant_id, outlet_id)`; `ix_menu_effective (tenant_id, property_id, effective_from, effective_to)`.
**Relationships:** N:1 outlet; 1:N sections; 1:N item prices.
**Business rules:** Menus are effective-dated. An `active` menu with past `effective_to` is treated as inactive by application logic; historical orders do not depend on the menu row remaining active because prices are snapshotted on the order line.
