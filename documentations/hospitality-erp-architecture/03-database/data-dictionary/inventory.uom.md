# `inventory.uom`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(20)` | Yes | Unique within tenant, e.g. `EA`, `KG`, `L` |
| `name` | `varchar(120)` | Yes | — |
| `dimension` | `varchar(30)` | Yes | `quantity`, `weight`, `volume`, `length`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** none other than `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_uom_code (tenant_id, code)`; `uq_uom_tenant_id (tenant_id, id)` for composite FKs; `ck_uom_status`.
**Indexes:** primary key; `ix_uom_code (tenant_id, code)`; `ix_uom_dimension (tenant_id, dimension)`.
**Relationships:** 1:N conversions as source; 1:N conversions as target; 1:N items; 1:N movements.
**Business rules:** UOM codes are tenant-defined; no global unit table is imposed. Conversions are required before cross-UOM movements are posted (BR-INV-01).
