# `property.property`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `property`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | FK → organization |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `property_type` | `varchar(30)` | Yes | `hotel`, `villa`, `resort`, `boutique`, `other` |
| `timezone` | `varchar(80)` | Yes | Default from tenant |
| `status` | `varchar(20)` | Yes | `planning`, `active`, `inactive` |
| `address` | `jsonb` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, organization_id)`, `created_by`.
**Constraints:** `uq_property_code (tenant_id, code)`; `uq_property_tenant_id (tenant_id, id)` for composite FK support; `ck_property_type`; `ck_property_status`.
**Indexes:** primary key; `ix_property_org (tenant_id, organization_id)`; `ix_property_code (tenant_id, code)`.
**Relationships:** N:1 organization; 1:N property-legal-entity mappings; 1:N departments; 1:N settings; 1:N subscription property fees; 1:N accommodation units (C04).
**Business rules:** Region and currency are inherited from the tenant (R-15, R-07), not overridden per property. This table resolves the deferred FK in `tenancy.subscription_property_fee`. A property cannot move between tenants.
