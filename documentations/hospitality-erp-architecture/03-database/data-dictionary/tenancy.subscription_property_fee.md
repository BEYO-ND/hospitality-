# `tenancy.subscription_property_fee`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `tenancy`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `subscription_id` | `uuid` | Yes | FK → `tenancy.subscription.id` |
| `property_id` | `uuid` | Yes | Tenant-aware FK → `property.property.id` (added when that entity is specified) |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, subscription_id) → tenancy.subscription(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`.
**Constraints:** `ck_property_fee_dates`; `uq_property_fee_active (tenant_id, subscription_id, property_id, effective_from)`.
**Indexes:** primary key; `ix_property_fee_subscription (tenant_id, subscription_id)`; `ix_property_fee_property (tenant_id, property_id)`.
**Relationships:** N:1 subscription, N:1 property.
**Business rules:** One active fee per property per subscription. Deactivating a property fee is effective-dated, not a delete. A property cannot be billed twice in the same period.
