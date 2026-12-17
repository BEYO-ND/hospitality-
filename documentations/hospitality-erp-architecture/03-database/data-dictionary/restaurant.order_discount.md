# `restaurant.order_discount`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `sales_order_id` | `uuid` | Yes | FK → `restaurant.sales_order.id` |
| `order_line_id` | `uuid` | No | Null = order-level discount |
| `code` | `varchar(60)` | No | Tenant-defined promotion code; no hardcoded campaign |
| `discount_type` | `varchar(20)` | Yes | `percentage`, `fixed` |
| `rate` | `numeric(12,6)` | No | Required when `percentage` |
| `amount` | `numeric(18,4)` | Yes | Resolved discount in tenant currency |
| `reason` | `varchar(160)` | No | — |
| `applied_by` | `uuid` | Yes | FK → `identity.user.id` |
| `applied_at` | `timestamptz` | Yes | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, sales_order_id) → restaurant.sales_order(tenant_id, property_id, id)`; `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`; `applied_by → identity.user(id)`.
**Constraints:** `ck_discount_type`; `ck_discount_value ((discount_type = 'percentage' AND rate IS NOT NULL AND rate >= 0) OR (discount_type = 'fixed' AND amount >= 0))`; `ck_discount_amount (amount >= 0)`.
**Indexes:** primary key; `ix_order_discount_order (tenant_id, sales_order_id)`; `ix_order_discount_line (tenant_id, order_line_id)`; `ix_order_discount_code (tenant_id, code)`.
**Relationships:** N:1 sales order; N:1 optional order line; N:1 applying user.
**Business rules:** Discounts are recorded as they were applied. Sum of resolved `amount` values must reconcile to order/line totals. Removing a discount is a new reversing adjustment, not a delete. Promotion codes are tenant data, not seeded business rules.
