# Logical Model — PMS Core (C04)

**Document ID:** DB-04
**Status:** Logical model for review. ERD C04 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This group covers accommodation inventory, categories, rate plans, seasons, rates, availability blocks and reservations. Guest profiles, folios, deposits, payments and refunds are defined in C05; domain charges posted to a folio stay in C05. No external channel or OTA integration is introduced here.

---

## 1. `pms.accommodation_category`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | e.g. `Deluxe Room`, `Pool Villa` |
| `category_type` | `varchar(30)` | Yes | `room`, `suite`, `villa`, `other` |
| `capacity_adults` | `integer` | Yes | Default `1`; must be ≥ 1 |
| `capacity_children` | `integer` | Yes | Default `0`; must be ≥ 0 |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_accommodation_category_code (tenant_id, property_id, code)`; `uq_category_tenant_id (tenant_id, id)`; `ck_category_capacity`; `ck_category_status`.
**Indexes:** primary key; `ix_category_property (tenant_id, property_id)`; `ix_category_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N accommodation units; 1:N rates.
**Business rules:** This is the shared category used by rooms, villas and other bookable units (BR-PMS-01). A category never spans properties. Capacity is used for validation only; it does not override unit-level attributes.

---

## 2. `pms.accommodation_unit`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `accommodation_category_id` | `uuid` | Yes | FK → `pms.accommodation_category.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | No | Optional display label |
| `status` | `varchar(20)` | Yes | `active`, `inactive`; housekeeping state lives in C13 |
| `floor` | `varchar(20)` | No | — |
| `area_sqm` | `numeric(12,2)` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_accommodation_unit_code (tenant_id, property_id, code)`; `uq_unit_tenant_id (tenant_id, id)`; `uq_unit_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_unit_status`.
**Indexes:** primary key; `ix_unit_property (tenant_id, property_id)`; `ix_unit_category (tenant_id, accommodation_category_id)`; `ix_unit_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; N:1 category; 1:N unit attributes; 1:N availability blocks; 1:N reservations.
**Business rules:** One row per physical bookable unit. Inactive units cannot be reserved. Region and currency are inherited from the tenant (R-15, R-07); no per-unit currency column.

---

## 3. `pms.accommodation_unit_attribute`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `key` | `varchar(80)` | Yes | e.g. `bed_type`, `view`, `villa_features` |
| `value` | `jsonb` | Yes | Typed value validated by application |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`.
**Constraints:** `uq_unit_attribute (tenant_id, accommodation_unit_id, key)`.
**Indexes:** primary key; `ix_unit_attribute_unit (tenant_id, accommodation_unit_id)`; GIN index on `value` for JSON queries.
**Relationships:** N:1 accommodation unit.
**Business rules:** This is the specialization mechanism for rooms, villas and other unit types (BR-PMS-01). No monetary value is stored as untyped JSON. Keys are tenant-defined, but a documented key catalog should be maintained in the data dictionary before implementation.

---

## 4. `pms.rate_plan`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `description` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_rate_plan_code (tenant_id, property_id, code)`; `uq_rate_plan_tenant_id (tenant_id, id)`; `ck_rate_plan_status`.
**Indexes:** primary key; `ix_rate_plan_property (tenant_id, property_id)`; `ix_rate_plan_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N rate-plan versions.
**Business rules:** A rate plan is a stable container; pricing changes create a new immutable version, never an in-place edit. Deactivating a plan does not rewrite existing reservations.

---

## 5. `pms.rate_plan_version`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `rate_plan_id` | `uuid` | Yes | FK → `pms.rate_plan.id` |
| `version_no` | `integer` | Yes | Starts at 1 per rate plan |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `expired` |
| `cancellation_policy` | `jsonb` | No | Typed rule snapshot, no external policy service |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, rate_plan_id) → pms.rate_plan(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_rate_plan_version (tenant_id, rate_plan_id, version_no)`; `uq_rate_plan_version_tenant_id (tenant_id, id)`; `ck_rate_plan_version_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_rate_plan_version_status`.
**Indexes:** primary key; `ix_rate_plan_version_plan (tenant_id, rate_plan_id)`; `ix_rate_plan_version_effective (tenant_id, property_id, effective_from, effective_to)`.
**Relationships:** N:1 rate plan; 1:N rates; 1:N reservations.
**Business rules:** An `active` or `expired` version is immutable; only `draft` versions may be edited. Overlapping active versions of the same rate plan are rejected. Reservations link to the exact version used at booking time, so later price changes never rewrite history (BR-PMS-03).

---

## 6. `pms.season`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property and start year |
| `name` | `varchar(120)` | Yes | — |
| `start_date` | `date` | Yes | Inclusive |
| `end_date` | `date` | Yes | Inclusive |
| `priority` | `integer` | Yes | Default `0`; higher wins on overlap |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_season_code (tenant_id, property_id, code, EXTRACT(YEAR FROM start_date))` — expression unique index; `uq_season_tenant_id (tenant_id, id)`; `ck_season_dates (end_date >= start_date)`; `ck_season_status`.
**Indexes:** primary key; `ix_season_property_dates (tenant_id, property_id, start_date, end_date)`; `ix_season_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N rates.
**Business rules:** Seasons are year-specific rows, not recurring templates in v1. A standard season row may be created per property/year to hold base rates. Overlapping seasons are allowed only with different priorities; the rate lookup chooses the highest-priority matching season.

---

## 7. `pms.rate`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `rate_plan_version_id` | `uuid` | Yes | FK → `pms.rate_plan_version.id` |
| `accommodation_category_id` | `uuid` | Yes | FK → `pms.accommodation_category.id` |
| `season_id` | `uuid` | No | Null = version-wide base rate |
| `amount` | `numeric(18,4)` | Yes | Tenant currency (R-07) |
| `min_stay_nights` | `integer` | Yes | Default `1` |
| `max_stay_nights` | `integer` | No | Null = no maximum |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, rate_plan_version_id) → pms.rate_plan_version(tenant_id, property_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `(tenant_id, season_id) → pms.season(tenant_id, id)`.
**Constraints:** `uq_rate_scope` expression unique index on `(tenant_id, rate_plan_version_id, accommodation_category_id, COALESCE(season_id, '00000000-0000-0000-0000-000000000000'::uuid), min_stay_nights, COALESCE(max_stay_nights, 0))`; `ck_rate_amount (amount >= 0)`; `ck_rate_stay_nights (max_stay_nights IS NULL OR max_stay_nights >= min_stay_nights)`.
**Indexes:** primary key; `ix_rate_version (tenant_id, rate_plan_version_id)`; `ix_rate_category (tenant_id, accommodation_category_id)`; `ix_rate_season (tenant_id, season_id)`.
**Relationships:** N:1 rate-plan version; N:1 accommodation category; N:1 optional season.
**Business rules:** Amounts are always in the tenant currency; no FX table or per-row currency (R-07). Rates are immutable with their version. Rate lookup order is: exact season + stay-length match, then season base, then version-wide base. No tax is embedded in a rate; tax is snapshotted on the reservation line (R-09).

---

## 8. `pms.reservation_status` — global lookup

**Owner:** D PMS · **Tenant-owned:** No · **PK:** `code varchar(30)`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `tentative`, `confirmed`, `checked_in`, `checked_out`, `cancelled`, `no_show` |
| `name` | `varchar(80)` | Yes | — |
| `blocks_availability` | `boolean` | Yes | R-13: true only for `confirmed` and `checked_in` |
| `is_terminal` | `boolean` | Yes | true for `checked_out`, `cancelled`, `no_show` |
| `sort_order` | `integer` | Yes | — |

**FKs:** none.
**Constraints:** primary key `code`; `ck_reservation_status_flags ((code IN ('confirmed','checked_in')) = blocks_availability)`.
**Indexes:** primary key.
**Relationships:** 1:N reservations; 1:N transitions as `from_code`; 1:N transitions as `to_code`.
**Business rules:** This lookup encodes R-13. `tentative` holds do not block availability and may expire; expiry is recorded as a cancellation with reason `tentative_expired`, not a seventh status.

---

## 9. `pms.reservation_status_transition` — global lookup

**Owner:** D PMS · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `from_code` | `varchar(30)` | Yes | FK → `pms.reservation_status.code` |
| `to_code` | `varchar(30)` | Yes | FK → `pms.reservation_status.code` |
| `is_allowed` | `boolean` | Yes | Default `true` |
| `description` | `text` | No | — |

**FKs:** `from_code → pms.reservation_status(code)`; `to_code → pms.reservation_status(code)`.
**Constraints:** `uq_status_transition (from_code, to_code)`; `ck_status_transition_not_self (from_code <> to_code)`.
**Indexes:** primary key; `ix_status_transition_from (from_code, to_code)`.
**Relationships:** N:1 status as source; N:1 status as target.
**Business rules:** Allowed transitions are `tentative → confirmed|cancelled|no_show`, `confirmed → checked_in|cancelled|no_show`, and `checked_in → checked_out`. Terminal statuses have no outgoing allowed transition. The application checks this table before changing status.

---

## 10. `pms.availability_block`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `start_date` | `date` | Yes | Inclusive |
| `end_date` | `date` | Yes | Exclusive |
| `reason` | `varchar(40)` | Yes | `maintenance`, `housekeeping`, `owner_use`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `released` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_availability_block (tenant_id, accommodation_unit_id, start_date, end_date, reason)`; `ck_availability_block_dates (end_date > start_date)`; `ck_availability_block_status`.
**Indexes:** primary key; `ix_availability_block_unit_dates (tenant_id, accommodation_unit_id, start_date, end_date)`; `ix_availability_block_property_dates (tenant_id, property_id, start_date, end_date)`.
**Relationships:** N:1 accommodation unit.
**Business rules:** Explicitly closes inventory; it is not a reservation and emits no billable usage event. Releasing a block sets `status = 'released'`; the row is not deleted. Open availability is derived: unit `active`, no active overlapping block, and no overlapping reservation in a status where `blocks_availability = true`.

---

## 11. `pms.reservation`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Human-readable booking reference, unique within tenant |
| `guest_profile_id` | `uuid` | Yes | Tenant-aware FK → `guests.guest_profile.id` (resolved in DB-05) |
| `accommodation_category_id` | `uuid` | Yes | FK → `pms.accommodation_category.id` |
| `accommodation_unit_id` | `uuid` | No | Nullable only while unassigned/tentative |
| `rate_plan_version_id` | `uuid` | No | Nullable for manual/comp bookings |
| `status_code` | `varchar(30)` | Yes | FK → `pms.reservation_status.code` |
| `check_in_date` | `date` | Yes | Inclusive |
| `check_out_date` | `date` | Yes | Exclusive |
| `adults` | `integer` | Yes | Default `1` |
| `children` | `integer` | Yes | Default `0` |
| `source` | `varchar(30)` | Yes | `direct`, `walk_in`, `phone`, `other` — no external channel in v1 |
| `tentative_expires_at` | `timestamptz` | No | Only for `tentative` holds |
| `checked_in_at` | `timestamptz` | No | — |
| `checked_out_at` | `timestamptz` | No | — |
| `cancelled_at` | `timestamptz` | No | — |
| `cancel_reason` | `varchar(120)` | No | Includes `tentative_expired` |
| `base_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `discount_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_rate` | `numeric(12,6)` | Yes | Default `0`; snapshotted rate (R-09) |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0` |
| `total_amount` | `numeric(18,4)` | Yes | `base_amount - discount_amount + tax_amount` |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `correlation_id` | `uuid` | No | Links outbox events for this booking |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, property_id, rate_plan_version_id) → pms.rate_plan_version(tenant_id, property_id, id)`; `status_code → pms.reservation_status(code)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_reservation_code (tenant_id, code)`; `uq_reservation_tenant_id (tenant_id, id)`; `ck_reservation_dates (check_out_date > check_in_date)`; `ck_reservation_guests (adults >= 1 AND children >= 0)`; `ck_reservation_amounts (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`; `ck_reservation_tentative_expiry (status_code <> 'tentative' OR tentative_expires_at IS NOT NULL)`; `ck_reservation_assignment (status_code NOT IN ('confirmed','checked_in','checked_out') OR accommodation_unit_id IS NOT NULL)`. Application-enforced invariant: `checked_out`, `cancelled` and `no_show` require the corresponding timestamp or cancellation reason.
**Indexes:** primary key; `ix_reservation_property (tenant_id, property_id, check_in_date)`; `ix_reservation_guest (tenant_id, guest_profile_id)`; `ix_reservation_status (tenant_id, status_code, check_in_date)`; `ix_reservation_tenant_unit_start (tenant_id, accommodation_unit_id, check_in_date, check_out_date)`; partial GiST exclusion constraint `ex_reservation_no_overlap` on `(tenant_id, accommodation_unit_id, daterange(check_in_date, check_out_date, '[)') WITH &&) WHERE status_code IN ('confirmed','checked_in') AND accommodation_unit_id IS NOT NULL` (requires `btree_gist`).
**Relationships:** N:1 property, guest profile, category, optional unit, optional rate-plan version, status; 1:N nightly rates; 1:N changes.
**Business rules:** R-13 confirmed: only `confirmed` and `checked_in` block overlap; `tentative` does not block and expires via `cancelled` with reason `tentative_expired`. A confirmed/checked-in/checked-out reservation must have a unit. Check-out is exclusive. All prices and tax rates are snapshotted; no later master-data edit rewrites them. `reservation.confirmed` is emitted through the outbox and maps to the billable usage metric in R-14. Folios, deposits and payments are in C05; this table stores the booking agreement only.

---

## 12. `pms.reservation_nightly_rate`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `reservation_id` | `uuid` | Yes | FK → `pms.reservation.id` |
| `stay_date` | `date` | Yes | One row per night |
| `base_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `discount_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_rate` | `numeric(12,6)` | Yes | Snapshot |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0` |
| `total_amount` | `numeric(18,4)` | Yes | Derived at write time |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |

**FKs:** `(tenant_id, property_id, reservation_id) → pms.reservation(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_reservation_nightly_rate (tenant_id, reservation_id, stay_date)`; `ck_nightly_rate_amounts (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`.
**Indexes:** primary key; `ix_nightly_rate_reservation (tenant_id, reservation_id, stay_date)`; `ix_nightly_rate_date (tenant_id, property_id, stay_date)`.
**Relationships:** N:1 reservation.
**Business rules:** Immutable once written. This preserves the seasonal/rate-plan decision for every night (BR-PMS-03) and supports occupancy/revenue reporting without recomputing historical rates. Sum of `total_amount` must equal `pms.reservation.total_amount`; enforced by application on write.

---

## 13. `pms.reservation_change`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `reservation_id` | `uuid` | Yes | FK → `pms.reservation.id` |
| `change_type` | `varchar(40)` | Yes | `created`, `status_changed`, `dates_changed`, `unit_changed`, `rate_changed`, `cancelled`, `guest_changed` |
| `from_values` | `jsonb` | No | Previous snapshot |
| `to_values` | `jsonb` | Yes | New snapshot |
| `old_status_code` | `varchar(30)` | No | FK → `pms.reservation_status.code` |
| `new_status_code` | `varchar(30)` | No | FK → `pms.reservation_status.code` |
| `reason` | `varchar(160)` | No | — |
| `correlation_id` | `uuid` | No | Same chain as reservation event |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `changed_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, reservation_id) → pms.reservation(tenant_id, property_id, id)`; `old_status_code`, `new_status_code → pms.reservation_status(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_reservation_change_type`. Application-enforced invariant: `change_type = 'status_changed'` requires both `old_status_code` and `new_status_code`.
**Indexes:** primary key; `ix_reservation_change_reservation (tenant_id, reservation_id, changed_at DESC)`; `ix_reservation_change_property (tenant_id, property_id, change_type, changed_at)`.
**Relationships:** N:1 reservation; N:1 optional old/new status.
**Business rules:** Append-only audit of reservation changes and cancellations (BR-PMS-04). A status change is valid only if `pms.reservation_status_transition.is_allowed = true`. Every write here is correlated with the outbox event that carries `reservation.confirmed` or other lifecycle events.

---

## 14. Review checklist for C04

- [x] Shared accommodation-unit model with category and typed attributes (BR-PMS-01).
- [x] R-13 lifecycle encoded in `reservation_status` and `reservation_status_transition`; only `confirmed`/`checked_in` block availability.
- [x] Overlap prevention designed as a partial GiST exclusion constraint plus the tenant/unit/date index required by DB-00.
- [x] Booking price, tax rate and per-night rates are snapshotted and immutable (BR-PMS-03).
- [x] Rate-plan versions and seasons are immutable/effective-dated; no in-place price rewrites.
- [x] Single tenant currency; no FX tables or per-row currency columns (R-07).
- [x] Generic tax-code snapshot; no hardcoded jurisdiction rules (R-09).
- [x] Availability is derived from unit status, blocks and blocking reservations; no duplicate availability state to reconcile.
- [x] `reservation.confirmed` mapped to the R-14 usage event via `correlation_id`.
- [x] Tenant-aware FK to `guests.guest_profile` confirmed by DB-05 (`03-database/schema-definitions/guests-folios.md`).
- [x] Tenant-aware FK to `finance.tax_code` confirmed by DB-11 (`03-database/schema-definitions/finance.md`).
- [ ] Entity names approved before C04 ERD is drawn.
