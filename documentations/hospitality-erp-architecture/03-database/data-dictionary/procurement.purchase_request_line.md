# `procurement.purchase_request_line`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `purchase_request_id` | `uuid` | Yes | FK → `procurement.purchase_request.id` |
| `line_no` | `integer` | Yes | — |
| `inventory_item_id` | `uuid` | No | FK → `inventory.item.id`; required for goods lines |
| `description` | `varchar(255)` | Yes | Used for services or unmatched goods |
| `uom_id` | `uuid` | No | FK → `inventory.uom.id`; required for goods lines |
| `quantity` | `numeric(18,4)` | Yes | — |
| `estimated_unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `needed_by` | `date` | No | — |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, purchase_request_id) → procurement.purchase_request(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_request_line (tenant_id, purchase_request_id, line_no)`; `ck_request_line_amounts (quantity > 0 AND estimated_unit_cost >= 0)`; `ck_request_goods_line (inventory_item_id IS NULL OR uom_id IS NOT NULL)`.
**Indexes:** primary key; `ix_request_line_request (tenant_id, purchase_request_id)`; `ix_request_line_item (tenant_id, inventory_item_id)`.
**Relationships:** N:1 request; N:1 optional inventory item/UOM/tax code.
**Business rules:** Goods lines carry both item and UOM; service lines may use description only. Estimated cost is planning data, not a posted price. Tax configuration is generic (R-09) and the reference is confirmed by DB-11.
