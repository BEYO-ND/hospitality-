# `tenancy.subscription_module`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `tenancy`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `subscription_id` | `uuid` | Yes | FK → subscription |
| `module_id` | `uuid` | Yes | FK → `platform.module.id` |
| `is_enabled` | `boolean` | Yes | — |
| `enabled_at` | `timestamptz` | No | — |
| `disabled_at` | `timestamptz` | No | — |
| `fee_amount` | `numeric(18,4)` | No | Optional module fee, tenant currency |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, subscription_id)`, `module_id`.
**Constraints:** `uq_subscription_module (tenant_id, subscription_id, module_id)`; `ck_module_dates (disabled_at IS NULL OR enabled_at IS NULL OR disabled_at >= enabled_at)`.
**Indexes:** primary key; `ix_subscription_module_subscription (tenant_id, subscription_id)`.
**Relationships:** N:1 subscription, N:1 module.
**Business rules:** Core modules are always enabled. Disabling a module hides its UI/API but preserves historical data. Re-enabling creates a new state record rather than resurrecting a deleted row.
