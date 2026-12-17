# `platform.usage_metric`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `platform`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(60)` | Yes | Globally unique |
| `name` | `varchar(120)` | Yes | — |
| `event_type` | `varchar(120)` | Yes | Matching outbox `event_type`, e.g. `reservation.confirmed` |
| `unit` | `varchar(40)` | Yes | `event`, `night`, `order` |
| `is_billable` | `boolean` | Yes | Default `true` |

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** none.
**Constraints:** `uq_usage_metric_code (code)`.
**Indexes:** primary key; `ix_usage_metric_event_type (event_type)`.
**Relationships:** 1:N `billing.usage_record` (defined in C14).
**Business rules:** Only outbox events with a registered, billable metric create usage records. Metric codes must be stable because billing history references them.
