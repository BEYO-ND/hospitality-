# `identity.password_reset_token`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` |
| `token_hash` | `varchar(255)` | Yes | Hash of the one-time token |
| `expires_at` | `timestamptz` | Yes | — |
| `used_at` | `timestamptz` | No | Set on first successful use |
| `requested_ip` | `varchar(64)` | No | Audit aid; IPv4/IPv6 text |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** C User Management and Security · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** `user_id → identity.user(id)`.
**Constraints:** `uq_password_reset_token_hash (token_hash)`; `ck_password_reset_expiry (expires_at > created_at)`.
**Indexes:** primary key; `ix_password_reset_user (user_id, created_at DESC)`.
**Relationships:** N:1 global user.
**Business rules:** Tokens are single-use and expire. Using a token revokes all existing sessions for that user (or for the selected membership once R-11 is confirmed). Plaintext tokens are never stored.
