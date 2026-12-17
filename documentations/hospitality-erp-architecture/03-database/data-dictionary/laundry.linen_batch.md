# `laundry.linen_batch`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `linen_type_id` | `uuid` | Yes | FK → `laundry.linen_type.id` |
| `inventory_batch_id` | `uuid` | No | FK → `inventory.batch.id` |
| `batch_number` | `varchar(80)` | Yes | Unique within linen type |
| `condition_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `quantity` | `numeric(18,4)` | Yes | Current linen units in this condition |
| `received_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, linen_type_id) → laundry.linen_type(tenant_id, id)`; `(tenant_id, property_id, inventory_batch_id) → inventory.batch(tenant_id, property_id, id)`; `condition_code → laundry.linen_condition(code)`.
**Constraints:** `uq_linen_batch_number (tenant_id, linen_type_id, batch_number)`; `uq_linen_batch_scope_id (tenant_id, property_id, id)`; `ck_linen_batch_quantity (quantity >= 0)`.
**Indexes:** primary key; `ix_linen_batch_type (tenant_id, linen_type_id)`; `ix_linen_batch_condition (tenant_id, condition_code)`; `ix_linen_batch_property (tenant_id, property_id)`.
**Relationships:** N:1 property, linen type, optional inventory batch, condition; 1:N job lines, condition logs and exceptions.
**Business rules:** Condition state is stored here and changed only through `laundry.linen_condition_log`. Batch identity is a number, not a QR/RFID tag. A condition change that affects stock emits an approved Inventory movement; the linen batch does not edit stock directly. A `discarded` batch has quantity `0` after its final adjustment.
