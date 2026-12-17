# `identity.user`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | `gen_random_uuid()` |
| `email` | `varchar(255)` | Yes | One identity per email (R-10); normalized to lowercase in application |
| `display_name` | `varchar(160)` | Yes | Preferred display name |
| `status` | `varchar(20)` | Yes | `active`, `suspended`, `locked`, `deactivated` |
| `email_verified_at` | `timestamptz` | No | — |
| `last_login_at` | `timestamptz` | No | — |
| `timezone` | `varchar(80)` | Yes | Default `UTC` |

**Owner:** C User Management and Security · **Tenant-owned:** No — global identity · **PK:** `id uuid`
**FKs:** none.
**Constraints:** `uq_user_email` on `(lower(email))`; `ck_user_status`.
**Indexes:** primary key; `ix_user_status (status)`.
**Relationships:** 1:N credentials, password-reset tokens, tenant memberships, platform-admin records.
**Business rules:** A global user is not a tenant and cannot access data without a verified tenant membership. Email changes require re-verification. Users are deactivated, not deleted, because `created_by` references them historically. No external identity provider is added by this model; adding one requires a new decision.
