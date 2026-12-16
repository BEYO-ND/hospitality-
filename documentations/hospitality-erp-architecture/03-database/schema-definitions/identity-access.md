# Logical Model — Identity and Access (C03)

**Document ID:** DB-03
**Status:** Logical model for review. ERD C03 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Decision status:** R-10 is Confirmed. R-11 (session strategy) and R-12 (per-property/department roles) remain **Proposed** and are modelled below as gated design reserves, not confirmed requirements.

---

## 1. `identity.user`

**Owner:** C User Management and Security · **Tenant-owned:** No — global identity · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | `gen_random_uuid()` |
| `email` | `varchar(255)` | Yes | One identity per email (R-10); normalized to lowercase in application |
| `display_name` | `varchar(160)` | Yes | Preferred display name |
| `status` | `varchar(20)` | Yes | `active`, `suspended`, `locked`, `deactivated` |
| `email_verified_at` | `timestamptz` | No | — |
| `last_login_at` | `timestamptz` | No | — |
| `timezone` | `varchar(80)` | Yes | Default `UTC` |
| `created_at` / `updated_at` | `timestamptz` | Yes | Convention |

**FKs:** none.
**Constraints:** `uq_user_email` on `(lower(email))`; `ck_user_status`.
**Indexes:** primary key; `ix_user_status (status)`.
**Relationships:** 1:N credentials, password-reset tokens, tenant memberships, platform-admin records.
**Business rules:** A global user is not a tenant and cannot access data without a verified tenant membership. Email changes require re-verification. Users are deactivated, not deleted, because `created_by` references them historically. No external identity provider is added by this model; adding one requires a new decision.

---

## 2. `identity.user_credential`

**Owner:** C User Management and Security · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` |
| `password_hash` | `varchar(255)` | Yes | Algorithm metadata stored with the hash; never plaintext |
| `password_changed_at` | `timestamptz` | Yes | — |
| `must_change_password` | `boolean` | Yes | Default `false` |
| `failed_attempts` | `integer` | Yes | Default `0` |
| `locked_until` | `timestamptz` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `user_id → identity.user(id)`.
**Constraints:** `uq_user_credential_user (user_id)`; `ck_credential_failed_attempts (failed_attempts >= 0)`.
**Indexes:** primary key; unique `(user_id)` covers lookup.
**Relationships:** N:1 global user.
**Business rules:** The authentication service owns password verification and lockout. Salted adaptive hashing is mandatory. A successful login resets `failed_attempts` and clears `locked_until`. Credentials are global; tenant context is resolved only after successful authentication.

---

## 3. `identity.password_reset_token`

**Owner:** C User Management and Security · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` |
| `token_hash` | `varchar(255)` | Yes | Hash of the one-time token |
| `expires_at` | `timestamptz` | Yes | — |
| `used_at` | `timestamptz` | No | Set on first successful use |
| `requested_ip` | `varchar(64)` | No | Audit aid; IPv4/IPv6 text |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `user_id → identity.user(id)`.
**Constraints:** `uq_password_reset_token_hash (token_hash)`; `ck_password_reset_expiry (expires_at > created_at)`.
**Indexes:** primary key; `ix_password_reset_user (user_id, created_at DESC)`.
**Relationships:** N:1 global user.
**Business rules:** Tokens are single-use and expire. Using a token revokes all existing sessions for that user (or for the selected membership once R-11 is confirmed). Plaintext tokens are never stored.

---

## 4. `identity.tenant_membership`

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | FK → `tenancy.tenant.id` |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` (global user, R-10) |
| `status` | `varchar(20)` | Yes | `invited`, `active`, `suspended`, `removed` |
| `joined_at` | `timestamptz` | No | — |
| `invited_by` | `uuid` | No | FK → `identity.user.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `user_id`, `invited_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_membership (tenant_id, user_id)`; `uq_membership_tenant_id (tenant_id, id)`; `uq_membership_scope_id (tenant_id, id, user_id)` for composite FKs; `ck_membership_status`.
**Indexes:** primary key; `ix_membership_user (user_id)`; `ix_membership_tenant_status (tenant_id, status)`.
**Relationships:** N:1 tenant; N:1 global user; 1:N sessions; 1:N tenant-wide role assignments; 1:N scoped assignments (proposed); 1:N invitations accepted into this membership.
**Business rules:** R-10 confirmed: one global user may belong to many tenants, with roles and scope carried per membership. A removed or suspended membership denies access immediately. Memberships are never deleted; status changes are audited. RLS uses `tenant_id`, which is server-derived from the verified membership, not from the request body.

---

## 5. `identity.role`

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(60)` | Yes | Unique within tenant; stable |
| `name` | `varchar(120)` | Yes | — |
| `description` | `text` | No | — |
| `is_system` | `boolean` | Yes | Provisioned role code; default `false` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_role_code (tenant_id, code)`; `uq_role_tenant_id (tenant_id, id)`; `ck_role_status`.
**Indexes:** primary key; `ix_role_tenant (tenant_id, status)`; `ix_role_code (tenant_id, code)`.
**Relationships:** 1:N role permissions; 1:N membership roles; 1:N scoped role assignments (proposed); 1:N invitations with an initial role.
**Business rules:** Roles are tenant-local; a global role would imply cross-tenant access and is not used. `is_system = true` roles are created at tenant provisioning and have immutable codes. Platform administration remains in `platform.platform_admin`, not in tenant roles.

---

## 6. `identity.permission`

**Owner:** C User Management and Security · **Tenant-owned:** No — global catalog · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(120)` | Yes | Stable technical code, e.g. `pms.reservation.create` |
| `module_code` | `varchar(40)` | Yes | FK → `platform.module.code` |
| `description` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `module_code → platform.module(code)` (global-to-global; no tenant column).
**Constraints:** `uq_permission_code (code)`.
**Indexes:** primary key; `ix_permission_module (module_code)`.
**Relationships:** 1:N role permissions.
**Business rules:** Permissions describe actions only; data scope is resolved separately. Permission codes are stable because audit logs and API policies reference them. No tenant-specific or jurisdiction-specific permissions are seeded.

---

## 7. `identity.role_permission`

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `role_id` | `uuid` | Yes | FK → `identity.role.id` |
| `permission_id` | `uuid` | Yes | FK → `identity.permission.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, role_id) → identity.role(tenant_id, id)`; `permission_id → identity.permission(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_role_permission (tenant_id, role_id, permission_id)`.
**Indexes:** primary key; `ix_role_permission_role (tenant_id, role_id)`; `ix_role_permission_permission (tenant_id, permission_id)`.
**Relationships:** N:1 role; N:1 global permission.
**Business rules:** Authorization is deny-by-default and additive: a grant adds a permission, and there are no explicit deny rows in v1. Permission changes take effect on the next authorization cache refresh and are audited.

---

## 8. `identity.tenant_membership_role`

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `membership_id` | `uuid` | Yes | FK → `identity.tenant_membership.id` |
| `role_id` | `uuid` | Yes | FK → `identity.role.id` |
| `status` | `varchar(20)` | Yes | `active`, `inactive`; default `active` |
| `assigned_by` | `uuid` | Yes | FK → `identity.user.id` |
| `assigned_at` | `timestamptz` | Yes | — |
| `revoked_at` | `timestamptz` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, membership_id) → identity.tenant_membership(tenant_id, id)`; `(tenant_id, role_id) → identity.role(tenant_id, id)`; `assigned_by → identity.user(id)`.
**Constraints:** `uq_membership_role (tenant_id, membership_id, role_id)`; `ck_membership_role_status`; `ck_membership_role_revocation (status = 'inactive' OR revoked_at IS NULL)`.
**Indexes:** primary key; `ix_membership_role_membership (tenant_id, membership_id)`; `ix_membership_role_role (tenant_id, role_id)`.
**Relationships:** N:1 membership; N:1 role.
**Business rules:** Confirmed baseline from R-10: a role assigned here applies tenant-wide across all properties and departments. A membership needs at least one active role to access the tenant. Multiple roles are unioned; conflicts are resolved by the most permissive grant because there are no deny rows. Revocation sets `status = 'inactive'` and `revoked_at`; the row is not deleted.

---

## 9. `identity.tenant_invitation`

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, initial_role_id) → identity.role(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_invitation_token_hash (token_hash)`; partial unique `uq_invitation_pending (tenant_id, email) WHERE status = 'pending'`; `ck_invitation_status`; `ck_invitation_expiry (expires_at > created_at)`. Application-enforced invariant: `status = 'accepted'` if and only if `accepted_at IS NOT NULL`.
**Indexes:** primary key; `ix_invitation_tenant_status (tenant_id, status, created_at DESC)`; `ix_invitation_email (email)`.
**Relationships:** N:1 tenant; N:1 optional initial role.
**Business rules:** An invitation grants no access by itself. Acceptance requires a global user with the matching email; it creates or activates `tenant_membership` and, if supplied, one `tenant_membership_role`. Expired or revoked invitations cannot be accepted. Only the hash of the token is stored.

---

## 10. `identity.scoped_role_assignment` — **PROPOSED R-12, not activated**

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `membership_id` | `uuid` | Yes | FK → `identity.tenant_membership.id` |
| `role_id` | `uuid` | Yes | FK → `identity.role.id` |
| `property_id` | `uuid` | No | FK → `property.property.id`; required for department scope |
| `department_id` | `uuid` | No | FK → `property.department.id`; must belong to `property_id` |
| `status` | `varchar(20)` | Yes | `active`, `inactive`; default `active` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `assigned_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, membership_id) → identity.tenant_membership(tenant_id, id)`; `(tenant_id, role_id) → identity.role(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `assigned_by → identity.user(id)`.
**Constraints:** `ck_scoped_role_target (property_id IS NOT NULL OR department_id IS NOT NULL)`; `ck_scoped_role_department (department_id IS NULL OR property_id IS NOT NULL)`; `ck_scoped_role_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_scoped_role_status`; partial unique `uq_scoped_role_active (tenant_id, membership_id, role_id, property_id, department_id) WHERE status = 'active' AND effective_to IS NULL`.
**Indexes:** primary key; `ix_scoped_role_membership (tenant_id, membership_id)`; `ix_scoped_role_property (tenant_id, property_id)`; `ix_scoped_role_department (tenant_id, property_id, department_id)`.
**Relationships:** N:1 membership; N:1 role; N:1 optional property; N:1 optional department.
**Business rules:** **Gated reserve only.** This table is not used for access decisions until R-12 is confirmed. If confirmed, a role assignment can be limited to one property or one department within that property; a department assignment always carries its property. A scoped grant is additive to tenant-wide grants from `tenant_membership_role`. A department in another property or tenant is rejected by the composite FK. Changes are effective-dated, never edited in place. If R-12 is rejected, this table is removed before C03 is finalized.

---

## 11. `identity.user_session` — **PROPOSED R-11, not activated**

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, membership_id, user_id) → identity.tenant_membership(tenant_id, id, user_id)`.
**Constraints:** `uq_session_refresh_token (refresh_token_hash)`; `uq_session_jti (access_token_jti)`; `ck_session_expiry (expires_at > created_at)`.
**Indexes:** primary key; `ix_session_membership (tenant_id, membership_id)`; `ix_session_user (tenant_id, user_id)`; `ix_session_expiry (expires_at)`.
**Relationships:** N:1 tenant membership.
**Business rules:** **Gated reserve only.** This table is not used until R-11 is confirmed. If confirmed, login creates one tenant-scoped server-side session after membership verification; the access token is short-lived and carries `tenant_id`, `membership_id` and `sid`. The refresh token and optional `jti` are hashed/stored here; plaintext tokens are never stored. Revoking the membership or password reset revokes the session. If R-11 is rejected, this table is replaced by the confirmed strategy before C03 is finalized.

---

## 12. `identity.sensitive_action_approval`

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `action_code` | `varchar(120)` | Yes | e.g. `tenant.settings.change` |
| `resource_type` | `varchar(80)` | Yes | Logical type name, not a SQL table name |
| `resource_id` | `uuid` | No | Target aggregate; FK enforced in the owning module |
| `requested_by` | `uuid` | Yes | FK → `identity.user.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `status` | `varchar(20)` | Yes | `pending`, `approved`, `rejected`, `cancelled` |
| `requested_at` | `timestamptz` | Yes | — |
| `decided_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `requested_by`, `approved_by → identity.user(id)`.
**Constraints:** `uq_approval_tenant_id (tenant_id, id)` for composite FKs; `ck_approval_status`; `ck_approval_dates (decided_at IS NULL OR decided_at >= requested_at)`. Application-enforced invariant: `status IN ('approved','rejected')` requires both `approved_by` and `decided_at`.
**Indexes:** primary key; `ix_approval_tenant_status (tenant_id, status, requested_at DESC)`; `ix_approval_resource (tenant_id, resource_type, resource_id)`.
**Relationships:** N:1 tenant; N:1 requesting user; N:1 optional approver.
**Business rules:** This is a generic sensitive-action gate, not a replacement for domain approvals such as purchase-order approval, which remain in `procurement`. Approval does not itself grant a permission; the underlying policy still checks role permissions and scope. Every decision is written to `audit`.

---

## 13. Review checklist for C03

- [x] R-10 implemented: one global `identity.user` per email; tenant memberships carry roles and scope.
- [x] `created_by`, `assigned_by`, `invited_by`, `requested_by` and `approved_by` reference global users.
- [x] Tenant-owned identity tables use `tenant_id`, composite FKs and RLS per DB-00.
- [x] Authorization is deny-by-default, additive, and separated from data scope.
- [x] Cross-schema FKs to `property.property` and `property.department` resolve to DB-02.
- [x] No platform-admin role duplicated here; no external identity provider introduced.
- [ ] R-11 session strategy remains **Proposed**; `user_session` is a gated reserve, not active design.
- [ ] R-12 scoped role assignment remains **Proposed**; `scoped_role_assignment` is a gated reserve, not active design.
- [ ] Entity names approved before C03 ERD is drawn.
