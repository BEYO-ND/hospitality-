# `procurement.supplier_return`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `goods_receipt_id` | `uuid` | No | FK → `procurement.goods_receipt.id` |
| `return_number` | `varchar(40)` | Yes | Unique within property |
| `returned_at` | `timestamptz` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `cancelled` |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, goods_receipt_id) → procurement.goods_receipt(tenant_id, property_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_return_number (tenant_id, property_id, return_number)`; `uq_supplier_return_tenant_id (tenant_id, id)`; `uq_supplier_return_scope_id (tenant_id, property_id, id)`; `ck_supplier_return_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_supplier_return_status`.
**Indexes:** primary key; `ix_supplier_return_property (tenant_id, property_id)`; `ix_supplier_return_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional receipt; 1:N lines.
**Business rules:** Posting emits a negative `inventory.stock_movement` per line through the approved Inventory interface. Posted returns are immutable; mistakes are corrected by a new receipt or reversal, not by editing the return.
