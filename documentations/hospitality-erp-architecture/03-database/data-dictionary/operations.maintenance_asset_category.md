# `operations.maintenance_asset_category`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_category_id` | `uuid` | No | Null = top-level |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, parent_category_id) → operations.maintenance_asset_category(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_maintenance_asset_category_code (tenant_id, code)`; `uq_maintenance_asset_category_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_category_no_self_parent (parent_category_id <> id)`; `ck_maintenance_asset_category_status`.
**Indexes:** primary key; `ix_maintenance_asset_category_parent (tenant_id, parent_category_id)`; `ix_maintenance_asset_category_code (tenant_id, code)`.
**Relationships:** self-referencing 1:N; 1:N maintenance assets.
**Business rules:** Operational classification only. Useful life and depreciation policy belong to `finance.asset_category` (DB-11), not here.
