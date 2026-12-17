# `identity.sensitive_action_approval`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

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

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `requested_by`, `approved_by → identity.user(id)`.
**Constraints:** `uq_approval_tenant_id (tenant_id, id)` for composite FKs; `ck_approval_status`; `ck_approval_dates (decided_at IS NULL OR decided_at >= requested_at)`. Application-enforced invariant: `status IN ('approved','rejected')` requires both `approved_by` and `decided_at`.
**Indexes:** primary key; `ix_approval_tenant_status (tenant_id, status, requested_at DESC)`; `ix_approval_resource (tenant_id, resource_type, resource_id)`.
**Relationships:** N:1 tenant; N:1 requesting user; N:1 optional approver.
**Business rules:** This is a generic sensitive-action gate, not a replacement for domain approvals such as purchase-order approval, which remain in `procurement`. Approval does not itself grant a permission; the underlying policy still checks role permissions and scope. Every decision is written to `audit`.
