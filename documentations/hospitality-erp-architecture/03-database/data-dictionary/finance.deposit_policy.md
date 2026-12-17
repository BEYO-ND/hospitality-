# `finance.deposit_policy`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `recognition_rule` | `varchar(40)` | Yes | `deferred_revenue`, `customer_deposit_liability`, `other` |
| `is_liability` | `boolean` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** none beyond `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_deposit_policy_code (tenant_id, code)`; `uq_deposit_policy_tenant_id (tenant_id, id)`; `ck_deposit_policy_status`.
**Indexes:** primary key; `ix_deposit_policy_code (tenant_id, code)`.
**Relationships:** referenced by `guests.deposit.deposit_policy_code` through application validation.
**Business rules:** Resolves the DB-05 deposit-policy catalog item (BR-ACC-07). Codes are tenant-defined; no jurisdiction-specific accounting rule is hardcoded (R-09).
