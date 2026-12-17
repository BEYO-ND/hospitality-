# `property.property_setting`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `property`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → property |
| `key` | `varchar(100)` | Yes | — |
| `value` | `jsonb` | Yes | — |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`.
**Constraints:** `uq_property_setting (tenant_id, property_id, key)`.
**Indexes:** primary key; `ix_property_setting_property (tenant_id, property_id)`.
**Relationships:** N:1 property.
**Business rules:** Property overrides of tenant/organization defaults. No monetary values outside tenant currency (R-07).
