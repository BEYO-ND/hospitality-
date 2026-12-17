# `platform.plan`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `platform`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | `gen_random_uuid()` |
| `code` | `varchar(40)` | Yes | Globally unique, immutable |
| `name` | `varchar(120)` | Yes | Display name |
| `description` | `text` | No | — |
| `billing_interval` | `varchar(20)` | Yes | `monthly` or `annual` |
| `is_active` | `boolean` | Yes | Default `true` |

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** none.
**Constraints:** `uq_plan_code (code)`; `ck_plan_billing_interval IN ('monthly','annual')`.
**Indexes:** primary key; `ix_plan_is_active (is_active)`.
**Relationships:** 1:N `platform.plan_module`; 1:N `tenancy.subscription`.
**Business rules:** A plan holds no global price. Amounts are negotiated on `tenancy.subscription` in the tenant currency (R-07) to avoid cross-currency pricing tables. Plan codes cannot change once published.
