# `guests.folio_line`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `idempotency_key` | `varchar(120)` | Yes | Unique per folio; event id or generated key |
| `line_type` | `varchar(30)` | Yes | `room_charge`, `restaurant_charge`, `extra_charge`, `service_charge`, `tax`, `discount`, `adjustment`, `reversal` |
| `source_module` | `varchar(40)` | Yes | `pms`, `restaurant`, `laundry`, `manual`, `other` |
| `source_id` | `uuid` | No | Aggregate id in the owning module; API/event link, not a DB FK |
| `source_event_id` | `uuid` | No | Outbox `event_id` that created the line |
| `description` | `varchar(255)` | Yes | — |
| `quantity` | `numeric(18,4)` | Yes | Default `1` |
| `unit_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `discount_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_rate` | `numeric(12,6)` | Yes | Default `0`; summary snapshot |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0`; must equal sum of `folio_line_tax` |
| `amount` | `numeric(18,4)` | Yes | `(unit_amount * quantity) - discount_amount + tax_amount` |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `status` | `varchar(20)` | Yes | `active`, `voided` |
| `reversal_of_line_id` | `uuid` | No | Self FK for correction lines |
| `finance_reference` | `varchar(120)` | No | Set by Finance interface; no direct finance write |
| `correlation_id` | `uuid` | No | Links outbox events |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `(tenant_id, property_id, reversal_of_line_id) → guests.folio_line(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_folio_line_idempotency (tenant_id, folio_id, idempotency_key)`; `uq_folio_line_tenant_id (tenant_id, id)`; `uq_folio_line_scope_id (tenant_id, property_id, id)`; `ck_folio_line_amounts (quantity > 0 AND unit_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0)`; `ck_folio_line_no_self_reversal (reversal_of_line_id <> id)`; `ck_folio_line_status`.
**Indexes:** primary key; `ix_folio_line_folio (tenant_id, folio_id, created_at DESC)`; `ix_folio_line_source (tenant_id, source_module, source_id)`; `ix_folio_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 folio; 1:N tax lines; N:1 optional reversed line; N:1 optional tax code.
**Business rules:** PMS owns the folio line; E owns the restaurant order. Prices, discounts and tax snapshots are preserved exactly as charged (BR-RES-06), including meal-package versions from the source event payload. Duplicate event delivery is prevented by `idempotency_key`. Corrections are reversal lines; active lines are never edited or deleted (BR-ACC-04). Finance posting occurs through the approved interface, with `finance_reference` recorded after confirmation.
