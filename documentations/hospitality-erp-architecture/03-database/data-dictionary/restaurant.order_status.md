# `restaurant.order_status`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `open`, `submitted`, `in_kitchen`, `ready`, `completed`, `cancelled`, `voided` |
| `name` | `varchar(80)` | Yes | — |
| `is_terminal` | `boolean` | Yes | true for `completed`, `cancelled`, `voided` |
| `requires_kitchen` | `boolean` | Yes | true for `submitted`, `in_kitchen` |
| `sort_order` | `integer` | Yes | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** No · **PK:** `code varchar(30)`
**FKs:** none.
**Constraints:** primary key `code`; `ck_order_status_flags ((code IN ('completed','cancelled','voided')) = is_terminal)`.
**Indexes:** primary key.
**Relationships:** 1:N sales orders.
**Business rules:** Status codes are stable lookup values, not a PostgreSQL enum type. `completed` emits the billable `restaurant.order.completed` event (R-14); `cancelled` and `voided` do not.
