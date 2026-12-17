# `restaurant.kitchen_ticket`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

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

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`.
**Constraints:** `uq_kitchen_ticket_number (tenant_id, property_id, ticket_number)`; `uq_kitchen_ticket_tenant_id (tenant_id, id)`; `ck_kitchen_ticket_status`; `ck_kitchen_ticket_dates (completed_at IS NULL OR completed_at >= COALESCE(started_at, printed_at))`.
**Indexes:** primary key; `ix_kitchen_ticket_order (tenant_id, sales_order_id)`; `ix_kitchen_ticket_station_status (tenant_id, station, status, created_at)`.
**Relationships:** N:1 sales order; 1:N ticket lines.
**Business rules:** A ticket is a kitchen instruction derived from an order, not a second sales record. It carries no price or payment. One order may produce multiple station tickets.
