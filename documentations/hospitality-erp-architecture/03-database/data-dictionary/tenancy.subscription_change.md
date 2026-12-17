# `tenancy.subscription_change`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `tenancy`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `subscription_id` | `uuid` | Yes | FK → subscription |
| `change_type` | `varchar(40)` | Yes | `plan_change`, `module_toggle`, `property_add`, `property_remove`, `status_change` |
| `from_value` | `jsonb` | No | Previous snapshot |
| `to_value` | `jsonb` | Yes | New snapshot |
| `effective_at` | `timestamptz` | Yes | — |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, subscription_id)`, `approved_by`.
**Constraints:** `ck_subscription_change_type`.
**Indexes:** primary key; `ix_subscription_change_subscription (tenant_id, subscription_id, effective_at)`.
**Relationships:** N:1 subscription.
**Business rules:** Subscription changes are append-only. The current state is derived from the latest effective change, and invoices use the snapshot that applied at billing time.
