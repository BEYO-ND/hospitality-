# `procurement.goods_receipt`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id`; receiving entity |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `purchase_order_id` | `uuid` | No | FK → `procurement.purchase_order.id` |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `receipt_number` | `varchar(40)` | Yes | Unique within property |
| `received_at` | `timestamptz` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `cancelled` |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_goods_receipt_number (tenant_id, property_id, receipt_number)`; `uq_goods_receipt_tenant_id (tenant_id, id)`; `uq_goods_receipt_scope_id (tenant_id, property_id, id)`; `ck_goods_receipt_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_goods_receipt_status`.
**Indexes:** primary key; `ix_goods_receipt_property (tenant_id, property_id)`; `ix_goods_receipt_order (tenant_id, purchase_order_id)`; `ix_goods_receipt_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional order, warehouse; 1:N lines.
**Business rules:** Posting is the only transition that creates stock: one `inventory.stock_movement` per line with `source_module = 'procurement'`, `source_id = goods_receipt_line.id` and a unique idempotency key. The posted receipt becomes immutable; corrections use supplier returns or reversal movements. `legal_entity_id` is snapshotted from the active property mapping.
