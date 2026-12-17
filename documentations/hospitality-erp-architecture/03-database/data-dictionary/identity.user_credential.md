# `identity.user_credential`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` |
| `password_hash` | `varchar(255)` | Yes | Algorithm metadata stored with the hash; never plaintext |
| `password_changed_at` | `timestamptz` | Yes | — |
| `must_change_password` | `boolean` | Yes | Default `false` |
| `failed_attempts` | `integer` | Yes | Default `0` |
| `locked_until` | `timestamptz` | No | — |

**Owner:** C User Management and Security · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** `user_id → identity.user(id)`.
**Constraints:** `uq_user_credential_user (user_id)`; `ck_credential_failed_attempts (failed_attempts >= 0)`.
**Indexes:** primary key; unique `(user_id)` covers lookup.
**Relationships:** N:1 global user.
**Business rules:** The authentication service owns password verification and lockout. Salted adaptive hashing is mandatory. A successful login resets `failed_attempts` and clears `locked_until`. Credentials are global; tenant context is resolved only after successful authentication.
