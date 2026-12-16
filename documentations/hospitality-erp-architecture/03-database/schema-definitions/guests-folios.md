# Logical Model — Guests and Folios (C05)

**Document ID:** DB-05
**Status:** Logical model for review. ERD C05 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This group owns guest profiles, folios, folio lines, authorization to charge, deposits, payments, allocations and refunds. Restaurant orders remain owned by E; charges arrive through an approved API/event link and are snapshotted here. Finance owns journals and ledger postings; PMS sends charges through an approved interface (BR-INT-03) and never writes finance tables directly. No payment gateway, QR or RFID integration is introduced.

---

## 1. `guests.guest_profile`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `user_id` | `uuid` | No | Optional link to global `identity.user` (R-10) |
| `guest_type` | `varchar(20)` | Yes | `individual`, `company` |
| `first_name` | `varchar(120)` | No | Required when `individual` |
| `last_name` | `varchar(120)` | No | Required when `individual` |
| `company_name` | `varchar(200)` | No | Required when `company` |
| `email` | `varchar(255)` | No | Normalized lowercase; not an identity key |
| `phone` | `varchar(40)` | No | — |
| `id_type` | `varchar(40)` | No | Generic document type; no jurisdiction templates |
| `id_number` | `varchar(80)` | No | — |
| `date_of_birth` | `date` | No | — |
| `address` | `jsonb` | No | Structured address |
| `preferences` | `jsonb` | No | Typed guest preferences, no monetary values |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`; `user_id`, `created_by → identity.user(id)`.
**Constraints:** `uq_guest_profile_user (tenant_id, user_id)`; `uq_guest_profile_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_guest_id_document (tenant_id, id_type, id_number) WHERE id_number IS NOT NULL`; `ck_guest_status`. Application-enforced invariant: `individual` requires a name, `company` requires `company_name`.
**Indexes:** primary key; `ix_guest_profile_tenant (tenant_id, status)`; `ix_guest_profile_email (tenant_id, email)`; `ix_guest_profile_phone (tenant_id, phone)`; `ix_guest_profile_user (tenant_id, user_id)`.
**Relationships:** N:1 optional global user; 1:N reservation links; 1:N folios; 1:N deposits; 1:N folio authorizations.
**Business rules:** A guest profile is a person/company record with history independent of any one reservation (glossary). It is not an authentication identity; `user_id` is optional and never grants access by itself. Email is not globally unique here because R-10's one-email rule applies to global users, not guest records. Profiles are deactivated, not deleted.

---

## 2. `guests.reservation_guest`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `reservation_id` | `uuid` | Yes | FK → `pms.reservation.id` |
| `guest_profile_id` | `uuid` | Yes | FK → `guests.guest_profile.id` |
| `guest_role` | `varchar(20)` | Yes | `primary`, `additional`, `child` |
| `is_folio_authorized` | `boolean` | Yes | Default `false`; resolved by `folio_authorization` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`.
**Constraints:** `uq_reservation_guest (tenant_id, reservation_id, guest_profile_id)`; `ck_reservation_guest_role`.
**Indexes:** primary key; `ix_reservation_guest_reservation (tenant_id, reservation_id)`; `ix_reservation_guest_profile (tenant_id, guest_profile_id)`.
**Relationships:** N:1 reservation; N:1 guest profile.
**Business rules:** Resolves the deferred FK in `pms.reservation`: the primary guest is also recorded here with `guest_role = 'primary'`. Additional guests do not inherit folio charging rights automatically; `is_folio_authorized` is derived from an active `guests.folio_authorization` row. A guest cannot be linked twice to the same reservation.

---

## 3. `guests.folio`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `guest_profile_id` | `uuid` | Yes | FK → `guests.guest_profile.id` |
| `reservation_id` | `uuid` | No | Null for walk-in/external-customer folios (BR-RES-05) |
| `legal_entity_id` | `uuid` | Yes | Snapshot from property↔legal-entity mapping (DB-02) |
| `accounting_book_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-11 → `finance.accounting_book.id` |
| `source_type` | `varchar(30)` | Yes | `reservation`, `walk_in`, `external_customer`, `other` |
| `status` | `varchar(20)` | Yes | `open`, `closed`, `cancelled` |
| `opened_at` | `timestamptz` | Yes | — |
| `closed_at` | `timestamptz` | No | — |
| `finance_reference` | `varchar(120)` | No | Journal/export reference set by Finance interface |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_folio_code (tenant_id, property_id, code)`; `uq_folio_tenant_id (tenant_id, id)`; `uq_folio_scope_id (tenant_id, property_id, id)`. Application-enforced invariant: `status = 'closed'` if and only if `closed_at IS NOT NULL`; `cancelled` folios also record `closed_at`.
**Indexes:** primary key; `ix_folio_property (tenant_id, property_id, opened_at DESC)`; `ix_folio_guest (tenant_id, guest_profile_id)`; `ix_folio_reservation (tenant_id, reservation_id)`; `ix_folio_status (tenant_id, status)`.
**Relationships:** N:1 property, guest profile, optional reservation, legal entity, accounting book; 1:N authorizations, lines, payments, deposits, refunds.
**Business rules:** A folio is the running account for one stay or one external-customer sale. `legal_entity_id` and `accounting_book_id` are snapshotted when opened, so later property mapping changes do not reassign history. No currency column exists: all amounts use the tenant currency (R-07). Outstanding balance is derived, not stored: active line total minus captured payment allocations plus processed refunds. Closed folios reject new active lines.

---

## 4. `guests.folio_authorization`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `guest_profile_id` | `uuid` | Yes | FK → `guests.guest_profile.id` |
| `module_code` | `varchar(40)` | Yes | FK → `platform.module.code`; e.g. `restaurant` |
| `max_amount` | `numeric(18,4)` | No | Null = no cap; tenant currency |
| `valid_from` | `timestamptz` | Yes | — |
| `valid_to` | `timestamptz` | No | Null = until folio closes |
| `status` | `varchar(20)` | Yes | `active`, `revoked`, `expired` |
| `granted_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `module_code → platform.module(code)`; `granted_by → identity.user(id)`.
**Constraints:** `uq_folio_authorization (tenant_id, folio_id, guest_profile_id, module_code)`; `ck_authorization_dates (valid_to IS NULL OR valid_to >= valid_from)`; `ck_authorization_amount (max_amount IS NULL OR max_amount >= 0)`; `ck_authorization_status`.
**Indexes:** primary key; `ix_authorization_folio (tenant_id, folio_id)`; `ix_authorization_guest (tenant_id, guest_profile_id, status)`; `ix_authorization_module (tenant_id, module_code, status)`.
**Relationships:** N:1 folio; N:1 guest profile; N:1 module.
**Business rules:** Implements BR-RES-04: an authorized hotel guest may charge restaurant purchases to the folio. A cross-module folio line is rejected unless an active authorization covers the guest, module and posting time. Cumulative authorized active lines must not exceed `max_amount` when set. Revocation is a status change, not a delete. External-customer folios may have an authorization for the purchasing contact but do not require a reservation.

---

## 5. `guests.folio_line`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `(tenant_id, property_id, reversal_of_line_id) → guests.folio_line(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_folio_line_idempotency (tenant_id, folio_id, idempotency_key)`; `uq_folio_line_tenant_id (tenant_id, id)`; `uq_folio_line_scope_id (tenant_id, property_id, id)`; `ck_folio_line_amounts (quantity > 0 AND unit_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0)`; `ck_folio_line_no_self_reversal (reversal_of_line_id <> id)`; `ck_folio_line_status`.
**Indexes:** primary key; `ix_folio_line_folio (tenant_id, folio_id, created_at DESC)`; `ix_folio_line_source (tenant_id, source_module, source_id)`; `ix_folio_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 folio; 1:N tax lines; N:1 optional reversed line; N:1 optional tax code.
**Business rules:** PMS owns the folio line; E owns the restaurant order. Prices, discounts and tax snapshots are preserved exactly as charged (BR-RES-06), including meal-package versions from the source event payload. Duplicate event delivery is prevented by `idempotency_key`. Corrections are reversal lines; active lines are never edited or deleted (BR-ACC-04). Finance posting occurs through the approved interface, with `finance_reference` recorded after confirmation.

---

## 6. `guests.folio_line_tax`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | — |
| `folio_line_id` | `uuid` | Yes | FK → `guests.folio_line.id` |
| `tax_code_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `calculation_order` | `integer` | Yes | Supports compound tax rules (R-09) |
| `tax_rate` | `numeric(12,6)` | Yes | Snapshot, never a hardcoded constant |
| `tax_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, folio_line_id) → guests.folio_line(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_folio_line_tax (tenant_id, folio_line_id, tax_code_id, calculation_order)`; `ck_folio_line_tax_amount (tax_amount >= 0 AND tax_rate >= 0)`.
**Indexes:** primary key; `ix_folio_line_tax_line (tenant_id, folio_line_id, calculation_order)`; `ix_folio_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 folio line; N:1 tax code.
**Business rules:** One row per applied tax component. The sum of `tax_amount` must equal `folio_line.tax_amount`; application enforces this on write. Rows are immutable. No jurisdiction-specific codes or rates are seeded (R-09).

---

## 7. `guests.deposit`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_deposit_tenant_id (tenant_id, id)` for composite FKs; `ck_deposit_amount (amount > 0)`; `ck_deposit_dates (applied_at IS NULL OR applied_at >= received_at)`; `ck_deposit_refund (status <> 'refunded' OR refunded_at IS NOT NULL)`; `ck_deposit_status`.
**Indexes:** primary key; `ix_deposit_property (tenant_id, property_id, received_at DESC)`; `ix_deposit_reservation (tenant_id, reservation_id)`; `ix_deposit_folio (tenant_id, folio_id)`; `ix_deposit_guest (tenant_id, guest_profile_id)`.
**Relationships:** N:1 property, guest profile, optional reservation, optional folio; 1:N payments; 1:N refunds.
**Business rules:** Implements BR-PMS-05 and BR-ACC-07. A deposit records the accounting intent and policy; `deposit_policy_code` is validated against the DB-11 `finance.deposit_policy` catalog. The physical receipt is a `folio_payment` with `deposit_id`. Exactly one captured payment may fund a deposit (partial unique index). Applying a deposit to a folio does not change its amount; it links the existing funds. Deposit accounting is sent to Finance through the approved interface, never by direct ledger writes.

---

## 8. `guests.folio_payment`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `deposit_id` | `uuid` | No | FK → `guests.deposit.id` when this payment funds a deposit |
| `idempotency_key` | `varchar(120)` | Yes | Unique per folio; prevents duplicate receipts |
| `method` | `varchar(30)` | Yes | `cash`, `card`, `bank_transfer`, `deposit`, `other` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `paid_at` | `timestamptz` | Yes | — |
| `reference` | `varchar(120)` | No | Internal receipt reference |
| `status` | `varchar(20)` | Yes | `captured`, `voided`, `refunded` |
| `finance_reference` | `varchar(120)` | No | Set by Finance interface |
| `correlation_id` | `uuid` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, deposit_id) → guests.deposit(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_folio_payment_idempotency (tenant_id, folio_id, idempotency_key)`; `uq_folio_payment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_payment_per_deposit (tenant_id, deposit_id) WHERE status = 'captured' AND deposit_id IS NOT NULL`; `ck_folio_payment_amount (amount > 0)`; `ck_folio_payment_status`.
**Indexes:** primary key; `ix_folio_payment_folio (tenant_id, folio_id, paid_at DESC)`; `ix_folio_payment_deposit (tenant_id, deposit_id)`; `ix_folio_payment_status (tenant_id, status)`.
**Relationships:** N:1 folio; N:1 optional deposit; 1:N allocations; 1:N refunds.
**Business rules:** Records money received. Card data is never stored; only generic method and internal reference. A refund is a separate `guests.refund` row, not a negative payment. Voided and refunded payments do not reduce the folio balance until a refund is processed. No external payment gateway is integrated in this blueprint.

---

## 9. `guests.payment_allocation`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `payment_id` | `uuid` | Yes | FK → `guests.folio_payment.id` |
| `folio_line_id` | `uuid` | Yes | FK → `guests.folio_line.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `allocated_at` | `timestamptz` | Yes | — |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, payment_id) → guests.folio_payment(tenant_id, property_id, id)`; `(tenant_id, property_id, folio_line_id) → guests.folio_line(tenant_id, property_id, id)`.
**Constraints:** `ck_payment_allocation_amount (amount > 0)`. Application-enforced invariant: payment and line belong to the same folio.
**Indexes:** primary key; `ix_allocation_payment (tenant_id, payment_id)`; `ix_allocation_line (tenant_id, folio_line_id)`; `ix_allocation_property (tenant_id, property_id, allocated_at)`.
**Relationships:** N:1 payment; N:1 folio line.
**Business rules:** One payment may cover many lines and one line may receive many payments. Sum of allocations for a payment must not exceed its captured amount; sum for a line must not exceed its active amount. Allocations are immutable; corrections use reversal lines and new payments/refunds. The folio balance is derived from allocations, not from a stored mutable total.

---

## 10. `guests.refund`

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `payment_id` | `uuid` | No | FK → `guests.folio_payment.id` being refunded |
| `deposit_id` | `uuid` | No | FK → `guests.deposit.id` being refunded |
| `approval_id` | `uuid` | No | FK → `identity.sensitive_action_approval.id` (DB-03) |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `reason` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `pending`, `approved`, `processed`, `rejected`, `cancelled` |
| `requested_by` | `uuid` | Yes | FK → `identity.user.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `processed_at` | `timestamptz` | No | — |
| `finance_reference` | `varchar(120)` | No | Set by Finance interface |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, payment_id) → guests.folio_payment(tenant_id, id)`; `(tenant_id, deposit_id) → guests.deposit(tenant_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `requested_by`, `approved_by → identity.user(id)`.
**Constraints:** `ck_refund_amount (amount > 0)`; `ck_refund_target (payment_id IS NOT NULL OR deposit_id IS NOT NULL)`; `ck_refund_status`. Application-enforced invariant: `approved`, `processed` and `rejected` require `approved_by`; `processed` also requires `processed_at`.
**Indexes:** primary key; `ix_refund_folio (tenant_id, folio_id, created_at DESC)`; `ix_refund_status (tenant_id, status)`; `ix_refund_deposit (tenant_id, deposit_id)`; `ix_refund_payment (tenant_id, payment_id)`.
**Relationships:** N:1 folio, optional payment, optional deposit, optional approval; N:1 requesting/approving user.
**Business rules:** Refunds require approval through the generic identity approval gate when the configured threshold is met (DB-03). A processed refund increases the derived folio balance and marks the target payment or deposit as `refunded`. Refunds are posted to Finance through the approved interface; no direct ledger write. Amounts never exceed the remaining captured/refundable target amount.

---

## 11. Review checklist for C05

- [x] Deferred `pms.reservation.guest_profile_id` FK resolved by `guests.guest_profile`.
- [x] Guest profiles are independent of reservations; optional global-user link does not grant access (R-10).
- [x] Folios support reservation stays, walk-ins and external-customer direct sales (BR-RES-05).
- [x] Authorized restaurant-to-folio charging implemented by `folio_authorization` (BR-RES-04).
- [x] Prices, package versions, discounts and taxes are snapshotted on folio lines (BR-RES-06).
- [x] Compound tax components preserved in `folio_line_tax`; no hardcoded rates or jurisdictions (R-09).
- [x] Deposits, payments, allocations and refunds cover BR-PMS-05; balances are derived, not stored.
- [x] Deposit accounting policy is tenant-defined and routed through the Finance interface (BR-ACC-07, BR-INT-03).
- [x] Single tenant currency; no FX tables, no per-row currency, no external payment gateway (R-07).
- [x] Duplicate cross-module charges blocked by `idempotency_key`; corrections are reversal rows.
- [x] Tenant-aware FK to `finance.accounting_book` confirmed by DB-11 (`03-database/schema-definitions/finance.md`).
- [x] Tenant-aware FKs to `finance.tax_code` confirmed by DB-11.
- [x] `deposit_policy_code` catalog confirmed by DB-11 as `finance.deposit_policy`.
- [ ] Entity names approved before C05 ERD is drawn.
