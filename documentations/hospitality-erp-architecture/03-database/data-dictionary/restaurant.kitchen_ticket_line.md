# `restaurant.kitchen_ticket_line`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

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

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, kitchen_ticket_id) → restaurant.kitchen_ticket(tenant_id, property_id, id)`; `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`.
**Constraints:** `uq_ticket_line (tenant_id, kitchen_ticket_id, order_line_id)`; `ck_ticket_line_quantity (quantity > 0 AND prepared_quantity >= 0 AND prepared_quantity <= quantity)`; `ck_ticket_line_status`.
**Indexes:** primary key; `ix_ticket_line_ticket (tenant_id, kitchen_ticket_id, status)`; `ix_ticket_line_order_line (tenant_id, order_line_id)`.
**Relationships:** N:1 ticket; N:1 order line.
**Business rules:** Supports partial preparation through `prepared_quantity`. Cancelling a ticket line does not cancel the sales line; the sales order remains the financial record. No QR/RFID scan is used.
