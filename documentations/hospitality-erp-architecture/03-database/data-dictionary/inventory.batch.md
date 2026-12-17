# `inventory.batch`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `batch_number` | `varchar(80)` | Yes | Unique within item |
| `received_at` | `timestamptz` | No | — |
| `expiry_date` | `date` | No | — |
| `supplier_id` | `uuid` | No | Tenant-aware FK confirmed by DB-09 → `procurement.supplier.id` |
| `status` | `varchar(20)` | Yes | `active`, `expired`, `used` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`.
**Constraints:** `uq_batch_number (tenant_id, item_id, batch_number)`; `uq_batch_tenant_id (tenant_id, id)` for composite FKs; `uq_batch_scope_id (tenant_id, property_id, id)`; `ck_batch_status`.
**Indexes:** primary key; `ix_batch_item (tenant_id, item_id)`; `ix_batch_expiry (tenant_id, expiry_date)`; `ix_batch_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 item; N:1 optional supplier; 1:N movements; 1:N balances; 1:N cost layers.
**Business rules:** Batches are required when `item.is_batch_tracked`; expiry requires `item.is_expiry_tracked`. When `item.property_id` is not null it must equal `batch.property_id`; tenant-wide items may be batched in any property. This property match is enforced by trigger/application policy because the parent `property_id` may be null. Batch identity is recorded by number, not QR/RFID. Supplier linkage is resolved by DB-09; the native laundry provider with this optional link is defined by DB-10 under R-22.
