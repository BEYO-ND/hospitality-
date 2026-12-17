# `finance.asset_category`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `useful_life_months` | `integer` | Yes | — |
| `depreciation_method` | `varchar(30)` | Yes | `straight_line`, `none` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** none beyond `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_asset_category_code (tenant_id, code)`; `uq_asset_category_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_category_life (useful_life_months >= 0)`; `ck_asset_category_method`; `ck_asset_category_status`.
**Indexes:** primary key; `ix_asset_category_code (tenant_id, code)`.
**Relationships:** 1:N assets.
**Business rules:** Depreciation policy is tenant-defined data; no country-specific useful life is seeded. `none` means no periodic depreciation is generated.
