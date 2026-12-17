# `pms.reservation`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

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

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, property_id, rate_plan_version_id) → pms.rate_plan_version(tenant_id, property_id, id)`; `status_code → pms.reservation_status(code)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_reservation_code (tenant_id, code)`; `uq_reservation_tenant_id (tenant_id, id)`; `ck_reservation_dates (check_out_date > check_in_date)`; `ck_reservation_guests (adults >= 1 AND children >= 0)`; `ck_reservation_amounts (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`; `ck_reservation_tentative_expiry (status_code <> 'tentative' OR tentative_expires_at IS NOT NULL)`; `ck_reservation_assignment (status_code NOT IN ('confirmed','checked_in','checked_out') OR accommodation_unit_id IS NOT NULL)`. Application-enforced invariant: `checked_out`, `cancelled` and `no_show` require the corresponding timestamp or cancellation reason.
**Indexes:** primary key; `ix_reservation_property (tenant_id, property_id, check_in_date)`; `ix_reservation_guest (tenant_id, guest_profile_id)`; `ix_reservation_status (tenant_id, status_code, check_in_date)`; `ix_reservation_tenant_unit_start (tenant_id, accommodation_unit_id, check_in_date, check_out_date)`; partial GiST exclusion constraint `ex_reservation_no_overlap` on `(tenant_id, accommodation_unit_id, daterange(check_in_date, check_out_date, '[)') WITH &&) WHERE status_code IN ('confirmed','checked_in') AND accommodation_unit_id IS NOT NULL` (requires `btree_gist`).
**Relationships:** N:1 property, guest profile, category, optional unit, optional rate-plan version, status; 1:N nightly rates; 1:N changes.
**Business rules:** R-13 confirmed: only `confirmed` and `checked_in` block overlap; `tentative` does not block and expires via `cancelled` with reason `tentative_expired`. A confirmed/checked-in/checked-out reservation must have a unit. Check-out is exclusive. All prices and tax rates are snapshotted; no later master-data edit rewrites them. `reservation.confirmed` is emitted through the outbox and maps to the billable usage metric in R-14. Folios, deposits and payments are in C05; this table stores the booking agreement only.
