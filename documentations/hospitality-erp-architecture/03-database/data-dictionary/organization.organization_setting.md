# `organization.organization_setting`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `organization`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | FK → organization |
| `key` | `varchar(100)` | Yes | — |
| `value` | `jsonb` | Yes | Validated by application |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, organization_id) → organization.organization(tenant_id, id)`.
**Constraints:** `uq_organization_setting (tenant_id, organization_id, key)`.
**Indexes:** primary key; `ix_organization_setting_org (tenant_id, organization_id)`.
**Relationships:** N:1 organization.
**Business rules:** Organization defaults only. Property-specific values belong in `property.property_setting`; tenant-wide values in `tenancy.tenant_setting`.
