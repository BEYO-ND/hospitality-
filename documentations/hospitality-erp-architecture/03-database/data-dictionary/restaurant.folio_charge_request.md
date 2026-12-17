# `restaurant.folio_charge_request`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `guest_profile_id` | `uuid` | Yes | FK → `guests.guest_profile.id` |
| `idempotency_key` | `varchar(120)` | Yes | Used by PMS consumer to deduplicate folio lines |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `pending`, `posted`, `rejected`, `reversed` |
| `event_id` | `uuid` | No | Outbox event that carried the request |
| `posted_at` | `timestamptz` | No | — |
| `failure_reason` | `varchar(255)` | No | — |
| `correlation_id` | `uuid` | No | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`.
**Constraints:** `uq_folio_charge_request (tenant_id, sales_order_id, folio_id, idempotency_key)`; `ck_folio_charge_amount (amount > 0)`; `ck_folio_charge_status`.
**Indexes:** primary key; `ix_folio_charge_order (tenant_id, sales_order_id)`; `ix_folio_charge_folio (tenant_id, folio_id)`; `ix_folio_charge_status (tenant_id, status, created_at)`.
**Relationships:** N:1 sales order, folio, guest profile.
**Business rules:** Implements BR-RES-04 through an API/event link, not a cross-schema write. PMS validates the matching `guests.folio_authorization` before posting; the consumer uses `idempotency_key` so duplicate events cannot double-charge the folio. Failed requests move to retry/dead-letter handling, and a reversal creates a new request rather than editing this row.
