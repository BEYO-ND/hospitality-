# `integrations.outbox_event`

**Source:** `03-database/schema-definitions/integrations.md` (DB-15, ERD C15)
**Schema:** `integrations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `event_id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `event_type` | `varchar(120)` | Yes | Stable domain event type, e.g. `reservation.confirmed` |
| `event_version` | `integer` | Yes | Default `1` |
| `property_id` | `uuid` | No | Set where the event is property-scoped |
| `occurred_at` | `timestamptz` | Yes | — |
| `aggregate_type` | `varchar(80)` | Yes | Source aggregate type, e.g. `reservation` |
| `aggregate_id` | `uuid` | Yes | Source aggregate id |
| `correlation_id` | `uuid` | No | Optional logical correlation to another event |
| `payload` | `jsonb` | Yes | Default `{}` |
| `status` | `varchar(20)` | Yes | `pending`, `published`, `failed`, `dead_letter` |
| `published_at` | `timestamptz` | No | — |
| `attempts` | `integer` | Yes | Default `0` |
| `next_attempt_at` | `timestamptz` | No | Set for failed events awaiting retry |
| `dead_letter_reason` | `text` | No | Required when status is `dead_letter` |

**Owner:** N Notifications and Integrations · **Tenant-owned:** Yes · **PK:** `event_id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_outbox_event (tenant_id, event_id)`; `uq_outbox_event_tenant_id (tenant_id, id)` for composite FKs; `ck_outbox_event_version (event_version > 0)`; `ck_outbox_event_attempts (attempts >= 0)`; `ck_outbox_event_status (status IN ('pending','published','failed','dead_letter'))`; `ck_outbox_event_published (status <> 'published' OR published_at IS NOT NULL)`; `ck_outbox_event_dead_letter (status <> 'dead_letter' OR dead_letter_reason IS NOT NULL)`; `ck_outbox_event_retry (status <> 'failed' OR next_attempt_at IS NOT NULL)`.
**Indexes:** primary key; `ix_outbox_event_tenant (tenant_id)`; `ix_outbox_event_status (tenant_id, status)`; `ix_outbox_event_property (tenant_id, property_id)`; `ix_outbox_event_attempts (tenant_id, attempts)`.
**Relationships:** N:1 tenant, optional property; 1:N dead letters and webhook deliveries.
**Business rules:** This is the single transactional outbox record. Consumers deduplicate on `event_id`; a duplicate delivery never creates a second effect. Failed events can retry via `attempts` and `next_attempt_at`; after the retry limit they move to `integrations.outbox_dead_letter`. Events never cross tenant boundaries.
