# `restaurant.sales_order`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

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

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `status_code → restaurant.order_status(code)`; `created_by → identity.user(id)`.
**Constraints:** `uq_sales_order_number (tenant_id, outlet_id, order_number)`; `uq_sales_order_tenant_id (tenant_id, id)`; `ck_sales_order_amounts (subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`; `ck_sales_order_completion (status_code <> 'completed' OR completed_at IS NOT NULL)`; `ck_sales_order_cancel (status_code NOT IN ('cancelled','voided') OR cancelled_at IS NOT NULL)`.
**Indexes:** primary key; `ix_sales_order_outlet (tenant_id, outlet_id, ordered_at DESC)`; `ix_sales_order_guest (tenant_id, guest_profile_id)`; `ix_sales_order_folio (tenant_id, folio_id)`; `ix_sales_order_status (tenant_id, status_code, ordered_at)`.
**Relationships:** N:1 outlet, optional guest/reservation/folio, status; 1:N lines, discounts, tickets, payments, folio-charge requests.
**Business rules:** Covers hotel-guest sales, walk-in/external-customer sales, takeaway, delivery, room service and events (BR-RES-01). `delivery` is an order type only; no third-party delivery integration is included. Amounts are snapshots and always in the tenant currency (R-07). Payment status is derived from `restaurant.payment`, not stored. On `completed`, an outbox event `restaurant.order.completed` is emitted for the R-14 usage metric.
