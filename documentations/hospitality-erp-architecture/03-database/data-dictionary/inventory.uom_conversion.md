# `inventory.uom_conversion`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `from_uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `to_uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `factor` | `numeric(18,6)` | Yes | 1 `from_uom` = `factor` `to_uom` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, from_uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, to_uom_id) → inventory.uom(tenant_id, id)`.
**Constraints:** `uq_uom_conversion (tenant_id, from_uom_id, to_uom_id, effective_from)`; `ck_uom_conversion (from_uom_id <> to_uom_id AND factor > 0)`; `ck_uom_conversion_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_uom_conversion_from (tenant_id, from_uom_id)`; `ix_uom_conversion_to (tenant_id, to_uom_id)`.
**Relationships:** N:1 source UOM; N:1 target UOM.
**Business rules:** Conversion factors are effective-dated and immutable once used by a posted movement. Cross-dimension conversion is rejected by application logic. Historical movements keep their own UOM and quantity; no conversion is recalculated later.
