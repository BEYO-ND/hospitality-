# `laundry.linen_type`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory.item.id`; the linen stock item |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | e.g. `bed_sheet`, `towel` |
| `size` | `varchar(80)` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_linen_type_code (tenant_id, code)`; `uq_linen_type_tenant_id (tenant_id, id)` for composite FKs; `ck_linen_type_status`.
**Indexes:** primary key; `ix_linen_type_item (tenant_id, inventory_item_id)`; `ix_linen_type_code (tenant_id, code)`.
**Relationships:** N:1 inventory item; 1:N linen batches; 1:N job lines; 1:N provider prices.
**Business rules:** Linen stock quantity and valuation live in Inventory (DB-08). This tenant-wide type must reference a tenant-wide inventory item (`inventory.item.property_id IS NULL`), enforced by trigger/application policy; property-specific linen stock is represented by `laundry.linen_batch.inventory_batch_id` in each property. This table adds laundry-specific classification only; it does not duplicate stock balances. No QR/RFID identifier is stored.
