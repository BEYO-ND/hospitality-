# `hr.leave_type`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `is_paid` | `boolean` | Yes | Default `true` |
| `requires_approval` | `boolean` | Yes | Default `true` |
| `accrual_rule` | `varchar(30)` | Yes | `none`, `monthly`, `annual`, `manual` |
| `default_entitlement_days` | `numeric(8,2)` | Yes | Default `0` |
| `carry_over_allowed` | `boolean` | Yes | Default `false` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_leave_type_code (tenant_id, code)`; `uq_leave_type_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_entitlement (default_entitlement_days >= 0)`; `ck_leave_accrual_rule`; `ck_leave_type_status`.
**Indexes:** primary key; `ix_leave_type_code (tenant_id, code)`.
**Relationships:** 1:N balances, requests and transactions.
**Business rules:** Tenant-defined leave catalogue. No jurisdiction-specific entitlement or holiday calendar is seeded.
