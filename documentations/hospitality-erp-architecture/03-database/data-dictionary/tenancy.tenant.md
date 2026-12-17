# `tenancy.tenant`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `tenancy`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Globally unique, immutable |
| `name` | `varchar(160)` | Yes | — |
| `region_code` | `varchar(40)` | Yes | R-15; selects deployment data stack |
| `currency_code` | `char(3)` | Yes | R-07; single currency for all amounts |
| `timezone` | `varchar(80)` | Yes | Default `UTC` |
| `status` | `varchar(20)` | Yes | `trial`, `active`, `suspended`, `cancelled` |
| `created_by` | `uuid` | No | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** No — this table *is* the tenant root · **PK:** `id uuid`
**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_tenant_code (code)`; `ck_tenant_status`; `ck_tenant_currency_code` (three uppercase letters).
**Indexes:** primary key; `ix_tenant_region (region_code)`.
**Relationships:** 1:N organizations, properties, legal entities, memberships, subscriptions.
**Business rules:** `region_code` changes require a data-migration procedure; it is not an ordinary edit. `currency_code` cannot change after any posted financial record exists. RLS context is derived from this row, never from a request body.
