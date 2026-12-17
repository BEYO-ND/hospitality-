# `laundry.job_event`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `job_id` | `uuid` | Yes | FK → `laundry.job.id` |
| `event_type` | `varchar(30)` | Yes | `created`, `collected`, `dispatched`, `received`, `completed`, `cancelled` |
| `occurred_at` | `timestamptz` | Yes | — |
| `recorded_by` | `uuid` | Yes | FK → `identity.user.id` |
| `notes` | `text` | No | — |
| `correlation_id` | `uuid` | No | — |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, job_id) → laundry.job(tenant_id, property_id, id)`; `recorded_by → identity.user(id)`.
**Constraints:** `uq_job_event (tenant_id, job_id, event_type, occurred_at)`; `ck_job_event_type`.
**Indexes:** primary key; `ix_job_event_job (tenant_id, job_id, occurred_at DESC)`.
**Relationships:** N:1 job; N:1 recording user.
**Business rules:** Append-only lifecycle history. The `completed` event is correlated with the R-14 usage event. No event is published to an external laundry platform.
