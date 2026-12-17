# Logical Model — Laundry (C10)

**Document ID:** DB-10
**Status:** Logical model for review. ERD C10 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This group owns native internal/outsourced laundry jobs, outsourced provider records, linen types, condition-tracked linen batches, job lifecycle events, condition logs, damage/missing/replacement exceptions and provider prices. Inventory owns linen stock quantities, batch valuation and all stock movements; Laundry stores only the returned `inventory.stock_movement` ids. Procurement owns supplier invoices; Finance owns AP, journals and payments. R-05 excludes QR/RFID and external laundry platform integration. R-21 defines explicit linen condition states. R-22 defines a native provider with an optional Procurement supplier link. Amounts are always in the tenant currency (R-07).

---

## 1. `laundry.linen_condition` — global lookup

**Owner:** I Laundry · **Tenant-owned:** No · **PK:** `code varchar(30)`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `clean`, `used`, `soiled`, `damaged`, `missing`, `discarded` |
| `name` | `varchar(80)` | Yes | — |
| `is_terminal` | `boolean` | Yes | true only for `discarded` |
| `sort_order` | `integer` | Yes | — |

**FKs:** none.
**Constraints:** primary key `code`; `ck_linen_condition_terminal ((code = 'discarded') = is_terminal)`.
**Indexes:** primary key.
**Relationships:** 1:N linen batches; 1:N job lines; 1:N condition logs as source and target.
**Business rules:** This lookup encodes R-21. Condition is recorded by explicit state, not by QR/RFID scan. `discarded` is terminal; a replacement is a new linen batch, not a reuse of the discarded one.

---

## 2. `laundry.linen_condition_transition` — global lookup

**Owner:** I Laundry · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `from_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `to_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `is_allowed` | `boolean` | Yes | Default `true` |
| `description` | `text` | No | — |

**FKs:** `from_code → laundry.linen_condition(code)`; `to_code → laundry.linen_condition(code)`.
**Constraints:** `uq_linen_condition_transition (from_code, to_code)`; `ck_linen_transition_not_self (from_code <> to_code)`.
**Indexes:** primary key; `ix_linen_transition_from (from_code, to_code)`.
**Relationships:** N:1 condition as source; N:1 condition as target.
**Business rules:** Allowed transitions are `clean → used|damaged`, `used → soiled|damaged|missing`, `soiled → clean|damaged|missing`, `damaged → discarded`, and `missing → clean` when recovered. The application checks this table before writing a condition log. Every non-allowed transition is rejected.

---

## 3. `laundry.linen_type`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory.item.id`; the linen stock item |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | e.g. `bed_sheet`, `towel` |
| `size` | `varchar(80)` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_linen_type_code (tenant_id, code)`; `uq_linen_type_tenant_id (tenant_id, id)` for composite FKs; `ck_linen_type_status`.
**Indexes:** primary key; `ix_linen_type_item (tenant_id, inventory_item_id)`; `ix_linen_type_code (tenant_id, code)`.
**Relationships:** N:1 inventory item; 1:N linen batches; 1:N job lines; 1:N provider prices.
**Business rules:** Linen stock quantity and valuation live in Inventory (DB-08). This tenant-wide type must reference a tenant-wide inventory item (`inventory.item.property_id IS NULL`), enforced by trigger/application policy; property-specific linen stock is represented by `laundry.linen_batch.inventory_batch_id` in each property. This table adds laundry-specific classification only; it does not duplicate stock balances. No QR/RFID identifier is stored.

---

## 4. `laundry.linen_batch`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `linen_type_id` | `uuid` | Yes | FK → `laundry.linen_type.id` |
| `inventory_batch_id` | `uuid` | No | FK → `inventory.batch.id` |
| `batch_number` | `varchar(80)` | Yes | Unique within linen type |
| `condition_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `quantity` | `numeric(18,4)` | Yes | Current linen units in this condition |
| `received_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, linen_type_id) → laundry.linen_type(tenant_id, id)`; `(tenant_id, property_id, inventory_batch_id) → inventory.batch(tenant_id, property_id, id)`; `condition_code → laundry.linen_condition(code)`.
**Constraints:** `uq_linen_batch_number (tenant_id, linen_type_id, batch_number)`; `uq_linen_batch_scope_id (tenant_id, property_id, id)`; `ck_linen_batch_quantity (quantity >= 0)`.
**Indexes:** primary key; `ix_linen_batch_type (tenant_id, linen_type_id)`; `ix_linen_batch_condition (tenant_id, condition_code)`; `ix_linen_batch_property (tenant_id, property_id)`.
**Relationships:** N:1 property, linen type, optional inventory batch, condition; 1:N job lines, condition logs and exceptions.
**Business rules:** Condition state is stored here and changed only through `laundry.linen_condition_log`. Batch identity is a number, not a QR/RFID tag. A condition change that affects stock emits an approved Inventory movement; the linen batch does not edit stock directly. A `discarded` batch has quantity `0` after its final adjustment.

---

## 5. `laundry.provider`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(200)` | Yes | — |
| `supplier_id` | `uuid` | No | FK → `procurement.supplier.id`; AP/payment link (R-22) |
| `contact` | `jsonb` | No | Structured contact data |
| `turnaround_days` | `integer` | No | Expected service time |
| `status` | `varchar(20)` | Yes | `active`, `inactive`, `blocked` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_provider_code (tenant_id, code)`; `uq_provider_tenant_id (tenant_id, id)` for composite FKs; `ck_provider_turnaround (turnaround_days IS NULL OR turnaround_days >= 0)`; `ck_provider_status`.
**Indexes:** primary key; `ix_provider_supplier (tenant_id, supplier_id)`; `ix_provider_code (tenant_id, code)`.
**Relationships:** N:1 optional supplier; 1:N prices; 1:N outsourced jobs.
**Business rules:** Resolves A-07 as R-22: this is a native provider record, not a supplier subtype and not an external platform connection. The optional supplier link is used for AP/payment through Procurement and Finance. Blocked providers cannot be selected on new outsourced jobs.

---

## 6. `laundry.provider_price`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `provider_id` | `uuid` | Yes | FK → `laundry.provider.id` |
| `linen_type_id` | `uuid` | Yes | FK → `laundry.linen_type.id` |
| `unit_price` | `numeric(18,4)` | Yes | Tenant currency |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, provider_id) → laundry.provider(tenant_id, id)`; `(tenant_id, linen_type_id) → laundry.linen_type(tenant_id, id)`.
**Constraints:** `uq_provider_price (tenant_id, provider_id, linen_type_id, effective_from)`; `ck_provider_price_amount (unit_price >= 0)`; `ck_provider_price_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_provider_price_status`.
**Indexes:** primary key; `ix_provider_price_provider (tenant_id, provider_id)`; `ix_provider_price_effective (tenant_id, effective_from, effective_to)`.
**Relationships:** N:1 provider; N:1 linen type.
**Business rules:** Provider prices are effective-dated and used to snapshot `unit_cost` on outsourced job lines. The applied price is never re-read from this table after a job is completed. No external price feed or platform contract is modelled.

---

## 7. `laundry.job`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `provider_id` | `uuid` | No | FK → `laundry.provider.id`; required when outsourced |
| `supplier_invoice_id` | `uuid` | No | FK → `procurement.supplier_invoice.id` |
| `job_number` | `varchar(40)` | Yes | Unique within property |
| `service_mode` | `varchar(20)` | Yes | `internal`, `outsourced` |
| `job_type` | `varchar(30)` | Yes | `wash`, `dry_clean`, `repair`, `other` |
| `status` | `varchar(20)` | Yes | `draft`, `collected`, `dispatched`, `received`, `completed`, `cancelled` |
| `collected_at` | `timestamptz` | No | — |
| `dispatch_at` | `timestamptz` | No | — |
| `expected_at` | `timestamptz` | No | — |
| `received_at` | `timestamptz` | No | — |
| `completed_at` | `timestamptz` | No | — |
| `total_cost` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, provider_id) → laundry.provider(tenant_id, id)`; `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_laundry_job_number (tenant_id, property_id, job_number)`; `uq_laundry_job_scope_id (tenant_id, property_id, id)`; `ck_job_provider ((service_mode = 'outsourced' AND provider_id IS NOT NULL) OR (service_mode = 'internal' AND provider_id IS NULL))`; `ck_job_dispatch (dispatch_at IS NULL OR collected_at IS NULL OR dispatch_at >= collected_at)`; `ck_job_receive (received_at IS NULL OR dispatch_at IS NULL OR received_at >= dispatch_at)`; `ck_job_cost (total_cost >= 0)`; `ck_laundry_job_status`.
**Indexes:** primary key; `ix_laundry_job_property (tenant_id, property_id)`; `ix_laundry_job_provider (tenant_id, provider_id)`; `ix_laundry_job_status (tenant_id, status, created_at DESC)`.
**Relationships:** N:1 property, optional provider/supplier invoice; 1:N lines; 1:N events.
**Business rules:** Internal jobs have no provider; outsourced jobs require one. An outsourced job may reference the Procurement supplier invoice created from the linked provider's supplier. Completion publishes `laundry.job.completed` as the R-14 usage event through the outbox. No external laundry platform event is consumed.

---

## 8. `laundry.job_line`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `job_id` | `uuid` | Yes | FK → `laundry.job.id` |
| `line_no` | `integer` | Yes | — |
| `linen_type_id` | `uuid` | Yes | FK → `laundry.linen_type.id` |
| `linen_batch_id` | `uuid` | No | FK → `laundry.linen_batch.id` |
| `condition_code` | `varchar(30)` | Yes | Observed condition; FK → `laundry.linen_condition.code` |
| `quantity` | `numeric(18,4)` | Yes | Linen units on this line |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot from provider price or internal rate; tenant currency |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * unit_cost` |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |
| `status` | `varchar(20)` | Yes | `planned`, `collected`, `dispatched`, `received`, `completed`, `cancelled` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, job_id) → laundry.job(tenant_id, property_id, id)`; `(tenant_id, linen_type_id) → laundry.linen_type(tenant_id, id)`; `(tenant_id, property_id, linen_batch_id) → laundry.linen_batch(tenant_id, property_id, id)`; `condition_code → laundry.linen_condition(code)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_laundry_job_line (tenant_id, job_id, line_no)`; `uq_laundry_job_line_scope_id (tenant_id, property_id, id)`; `ck_job_line_amounts (quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_job_line_status`.
**Indexes:** primary key; `ix_job_line_job (tenant_id, job_id)`; `ix_job_line_batch (tenant_id, linen_batch_id)`; `ix_job_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 job, linen type, optional batch/condition/movement; 1:N condition logs; 1:N exceptions.
**Business rules:** Condition is observed on the line and mirrored to the linked linen batch through a condition log. Stock effects are created in Inventory with `source_module = 'laundry'`; this line stores the returned movement id only. Batch identity is a number, not a QR/RFID tag. A completed line is immutable except for cancellation by a new corrective job.

---

## 9. `laundry.job_event`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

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

**FKs:** `(tenant_id, property_id, job_id) → laundry.job(tenant_id, property_id, id)`; `recorded_by → identity.user(id)`.
**Constraints:** `uq_job_event (tenant_id, job_id, event_type, occurred_at)`; `ck_job_event_type`.
**Indexes:** primary key; `ix_job_event_job (tenant_id, job_id, occurred_at DESC)`.
**Relationships:** N:1 job; N:1 recording user.
**Business rules:** Append-only lifecycle history. The `completed` event is correlated with the R-14 usage event. No event is published to an external laundry platform.

---

## 10. `laundry.linen_condition_log`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `linen_batch_id` | `uuid` | Yes | FK → `laundry.linen_batch.id` |
| `job_line_id` | `uuid` | No | FK → `laundry.job_line.id` |
| `from_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `to_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `quantity` | `numeric(18,4)` | Yes | Units affected |
| `reason` | `varchar(80)` | No | e.g. `collection`, `wash`, `damage_found`, `missing`, `recovered` |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `changed_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, linen_batch_id) → laundry.linen_batch(tenant_id, property_id, id)`; `(tenant_id, property_id, job_line_id) → laundry.job_line(tenant_id, property_id, id)`; `from_code`, `to_code → laundry.linen_condition(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_condition_log_quantity (quantity > 0)`; `ck_condition_log_change (from_code <> to_code)`.
**Indexes:** primary key; `ix_condition_log_batch (tenant_id, linen_batch_id, changed_at DESC)`; `ix_condition_log_line (tenant_id, job_line_id)`; `ix_condition_log_transition (tenant_id, from_code, to_code)`.
**Relationships:** N:1 linen batch, optional job line, source/target condition, changing user.
**Business rules:** Append-only and immutable. A change is valid only if `laundry.linen_condition_transition` allows `from_code → to_code`; this table implements R-21. The linked linen batch's current `condition_code` and `quantity` are updated in the same transaction. `damaged`, `missing` and `discarded` transitions also create a `laundry.linen_exception`.

---

## 11. `laundry.linen_exception`

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `linen_batch_id` | `uuid` | No | FK → `laundry.linen_batch.id` |
| `job_line_id` | `uuid` | No | FK → `laundry.job_line.id` |
| `exception_type` | `varchar(30)` | Yes | `damaged`, `missing`, `replacement` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `replacement_linen_type_id` | `uuid` | No | FK → `laundry.linen_type.id`; required for `replacement` |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * unit_cost` |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |
| `finance_journal_line_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.journal_line.id` |
| `status` | `varchar(20)` | Yes | `open`, `resolved`, `written_off` |
| `resolved_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, linen_batch_id) → laundry.linen_batch(tenant_id, property_id, id)`; `(tenant_id, property_id, job_line_id) → laundry.job_line(tenant_id, property_id, id)`; `(tenant_id, replacement_linen_type_id) → laundry.linen_type(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`; `(tenant_id, finance_journal_line_id) → finance.journal_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_exception_amounts (quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_exception_replacement (exception_type <> 'replacement' OR replacement_linen_type_id IS NOT NULL)`; `ck_exception_resolve (status = 'open' OR resolved_at IS NOT NULL)`; `ck_exception_status`.
**Indexes:** primary key; `ix_exception_batch (tenant_id, linen_batch_id)`; `ix_exception_type (tenant_id, exception_type, created_at DESC)`; `ix_exception_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 optional batch/job line/replacement type/movement/journal line; N:1 creating user.
**Business rules:** Implements BR-LAU-05. Damage and missing exceptions are created automatically by condition-log transitions; replacement exceptions create a new linen batch and an Inventory receipt. Any stock effect goes through Inventory; any expense journal is owned by Finance and referenced only after posting. No QR/RFID identification is used.

---

## 12. Review checklist for C10

- [x] R-21 applied: explicit linen condition states with a validated transition table; no QR/RFID.
- [x] R-22 applied: native `laundry.provider` with optional `procurement.supplier` FK; no external laundry platform integration.
- [x] A-06 and A-07 are resolved and recorded in the requirements register and glossary.
- [x] Internal and outsourced jobs are covered; outsourced jobs require a provider (BR-LAU-01).
- [x] Collection, dispatch, receipt and completion events are append-only and correlated with the outbox (BR-LAU-03, BR-INT-07).
- [x] Damaged, missing and replacement records derive from condition transitions (BR-LAU-05).
- [x] Inventory owns linen stock quantity, batches and valuation; Laundry stores returned movement ids only (BR-INT-04, R-04).
- [x] Outsourced job costs link to the Procurement supplier invoice; Finance alone posts AP and journals (BR-INT-05).
- [x] `laundry.job.completed` is mapped to the R-14 usage event.
- [x] Single tenant currency; no FX tables, per-row currency or external price feed (R-07).
- [x] Reports consume approved read models; no reporting tables are created here (BR-INT-06, R-18 confirmed).
- [x] Tenant-aware FK to `finance.journal_line` confirmed by DB-11 (`03-database/schema-definitions/finance.md`).
- [ ] Entity names approved before C10 ERD is drawn.
