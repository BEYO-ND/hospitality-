# `tenancy.tenant_setting`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `tenancy`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | FK → `tenancy.tenant.id` |
| `key` | `varchar(100)` | Yes | — |
| `value` | `jsonb` | Yes | — |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_tenant_setting (tenant_id, key)`.
**Indexes:** primary key; `ix_tenant_setting_tenant (tenant_id)`.
**Relationships:** N:1 tenant.
**Business rules:** Tenant-wide defaults only; property-specific settings belong in `property.property_setting`. No financial amounts are stored as untyped JSON.
