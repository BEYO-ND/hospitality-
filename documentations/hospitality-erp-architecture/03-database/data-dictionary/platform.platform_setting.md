# `platform.platform_setting`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `platform`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `key` | `varchar(100)` | Yes | Globally unique setting key |
| `value` | `jsonb` | Yes | Typed value with schema validation in application |
| `updated_at` | `timestamptz` | Yes | — |

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** none.
**Constraints:** `uq_platform_setting_key (key)`.
**Indexes:** primary key.
**Relationships:** none.
**Business rules:** No tenant-specific data is stored here. Secrets are never stored as plain JSON; they live in the secrets manager.
