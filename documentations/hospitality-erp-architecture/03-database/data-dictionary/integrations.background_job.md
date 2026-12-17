# `integrations.background_job`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `integrations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `job_type` | `varchar(80)` | Yes | e.g. `outbox_dispatcher`, `reporting_projection`, `notification_sender` |
| `schedule` | `varchar(160)` | Yes | Cron-like expression or explicit schedule; stored as text |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `last_run_at` | `timestamptz` | No | — |
| `next_run_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_background_job (tenant_id, job_type)`; `uq_background_job_tenant_id (tenant_id, id)` for composite FKs; `ck_background_job_status (status IN ('active','inactive'))`.
**Indexes:** primary key; `ix_background_job_tenant (tenant_id, status)`.
**Relationships:** N:1 tenant.
**Business rules:** Background jobs are tenant-scoped configuration; job execution is an application concern, not a stored business effect.
