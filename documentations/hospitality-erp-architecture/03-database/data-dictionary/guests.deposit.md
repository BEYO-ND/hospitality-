# `guests.deposit`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `guest_profile_id` | `uuid` | Yes | FK → `guests.guest_profile.id` |
| `reservation_id` | `uuid` | No | FK → `pms.reservation.id`; null for walk-in deposits |
| `folio_id` | `uuid` | No | FK → `guests.folio.id` once applied |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `deposit_policy_code` | `varchar(40)` | Yes | Tenant-defined accounting policy validated against `finance.deposit_policy.code` (DB-11) |
| `received_at` | `timestamptz` | Yes | — |
| `method` | `varchar(30)` | Yes | `cash`, `card`, `bank_transfer`, `other` |
| `reference` | `varchar(120)` | No | Internal receipt reference; no gateway token stored |
| `status` | `varchar(20)` | Yes | `held`, `applied`, `refunded`, `cancelled` |
| `applied_at` | `timestamptz` | No | — |
| `refunded_at` | `timestamptz` | No | — |
| `finance_reference` | `varchar(120)` | No | Journal/export reference from Finance interface |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_deposit_tenant_id (tenant_id, id)` for composite FKs; `ck_deposit_amount (amount > 0)`; `ck_deposit_dates (applied_at IS NULL OR applied_at >= received_at)`; `ck_deposit_refund (status <> 'refunded' OR refunded_at IS NOT NULL)`; `ck_deposit_status`.
**Indexes:** primary key; `ix_deposit_property (tenant_id, property_id, received_at DESC)`; `ix_deposit_reservation (tenant_id, reservation_id)`; `ix_deposit_folio (tenant_id, folio_id)`; `ix_deposit_guest (tenant_id, guest_profile_id)`.
**Relationships:** N:1 property, guest profile, optional reservation, optional folio; 1:N payments; 1:N refunds.
**Business rules:** Implements BR-PMS-05 and BR-ACC-07. A deposit records the accounting intent and policy; `deposit_policy_code` is validated against the DB-11 `finance.deposit_policy` catalog. The physical receipt is a `folio_payment` with `deposit_id`. Exactly one captured payment may fund a deposit (partial unique index). Applying a deposit to a folio does not change its amount; it links the existing funds. Deposit accounting is sent to Finance through the approved interface, never by direct ledger writes.
