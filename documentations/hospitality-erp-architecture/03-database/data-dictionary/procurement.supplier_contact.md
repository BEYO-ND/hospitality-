# `procurement.supplier_contact`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `contact_name` | `varchar(160)` | Yes | — |
| `role` | `varchar(80)` | No | e.g. `sales`, `billing`, `logistics` |
| `email` | `varchar(255)` | No | — |
| `phone` | `varchar(80)` | No | — |
| `is_primary` | `boolean` | Yes | Default `false` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`.
**Constraints:** `ck_contact_channel (email IS NOT NULL OR phone IS NOT NULL)`; partial unique `uq_supplier_primary_contact (tenant_id, supplier_id) WHERE is_primary = true`.
**Indexes:** primary key; `ix_supplier_contact_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 supplier.
**Business rules:** Contacts are communication data only; they do not create users or portal access. No external integration is implied.
