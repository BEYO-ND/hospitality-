# `identity.tenant_invitation`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `email` | `varchar(255)` | Yes | Normalized to lowercase |
| `initial_role_id` | `uuid` | No | FK → `identity.role.id`; assigned on acceptance |
| `status` | `varchar(20)` | Yes | `pending`, `accepted`, `expired`, `revoked` |
| `token_hash` | `varchar(255)` | Yes | Hash of the one-time invitation token |
| `expires_at` | `timestamptz` | Yes | — |
| `accepted_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, initial_role_id) → identity.role(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_invitation_token_hash (token_hash)`; partial unique `uq_invitation_pending (tenant_id, email) WHERE status = 'pending'`; `ck_invitation_status`; `ck_invitation_expiry (expires_at > created_at)`. Application-enforced invariant: `status = 'accepted'` if and only if `accepted_at IS NOT NULL`.
**Indexes:** primary key; `ix_invitation_tenant_status (tenant_id, status, created_at DESC)`; `ix_invitation_email (email)`.
**Relationships:** N:1 tenant; N:1 optional initial role.
**Business rules:** An invitation grants no access by itself. Acceptance requires a global user with the matching email; it creates or activates `tenant_membership` and, if supplied, one `tenant_membership_role`. Expired or revoked invitations cannot be accepted. Only the hash of the token is stored.
