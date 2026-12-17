# `identity.user_session`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | Also used as the access-token `sid` claim |
| `tenant_id` | `uuid` | Yes | Server-derived from the verified membership |
| `membership_id` | `uuid` | Yes | FK → `identity.tenant_membership.id` |
| `user_id` | `uuid` | Yes | Must match the membership's global user |
| `refresh_token_hash` | `varchar(255)` | Yes | Hash of the server-side refresh token |
| `access_token_jti` | `varchar(80)` | No | Revocation handle for short-lived access tokens |
| `expires_at` | `timestamptz` | Yes | Refresh-token/session expiry |
| `revoked_at` | `timestamptz` | No | — |
| `last_seen_at` | `timestamptz` | No | — |
| `ip_address` | `varchar(64)` | No | — |
| `user_agent` | `varchar(255)` | No | — |

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, membership_id, user_id) → identity.tenant_membership(tenant_id, id, user_id)`.
**Constraints:** `uq_session_refresh_token (refresh_token_hash)`; `uq_session_jti (access_token_jti)`; `ck_session_expiry (expires_at > created_at)`.
**Indexes:** primary key; `ix_session_membership (tenant_id, membership_id)`; `ix_session_user (tenant_id, user_id)`; `ix_session_expiry (expires_at)`.
**Relationships:** N:1 tenant membership.
**Business rules:** **Gated reserve only.** This table is not used until R-11 is confirmed. If confirmed, login creates one tenant-scoped server-side session after membership verification; the access token is short-lived and carries `tenant_id`, `membership_id` and `sid`. The refresh token and optional `jti` are hashed/stored here; plaintext tokens are never stored. Revoking the membership or password reset revokes the session. If R-11 is rejected, this table is replaced by the confirmed strategy before C03 is finalized.
