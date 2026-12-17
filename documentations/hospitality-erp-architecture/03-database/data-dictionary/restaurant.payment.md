# `restaurant.payment`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `idempotency_key` | `varchar(120)` | Yes | Unique per order; prevents duplicate receipts |
| `method` | `varchar(30)` | Yes | `cash`, `card`, `bank_transfer`, `folio_charge`, `other` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `paid_at` | `timestamptz` | Yes | — |
| `reference` | `varchar(120)` | No | Internal receipt reference |
| `folio_payment_id` | `uuid` | No | Tenant-aware FK confirmed by DB-05 → `guests.folio_payment.id` when `folio_charge` |
| `status` | `varchar(20)` | Yes | `captured`, `voided`, `refunded` |
| `finance_reference` | `varchar(120)` | No | Set by Finance interface |
| `correlation_id` | `uuid` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, folio_payment_id) → guests.folio_payment(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_restaurant_payment_idempotency (tenant_id, sales_order_id, idempotency_key)`; `ck_restaurant_payment_amount (amount > 0)`; `ck_folio_payment_method (method <> 'folio_charge' OR folio_payment_id IS NOT NULL)`; `ck_restaurant_payment_status`.
**Indexes:** primary key; `ix_restaurant_payment_order (tenant_id, sales_order_id, paid_at DESC)`; `ix_restaurant_payment_folio (tenant_id, folio_payment_id)`; `ix_restaurant_payment_status (tenant_id, status)`.
**Relationships:** N:1 sales order; N:1 optional folio payment.
**Business rules:** External customers may pay directly without a hotel reservation (BR-RES-05). For `folio_charge`, the DB-05 authorization and folio-charge request must already be successful; Restaurant never writes to `guests` directly. Card details are not stored. No external payment gateway is integrated in this blueprint.
