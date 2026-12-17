# `guests.folio`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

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

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_folio_code (tenant_id, property_id, code)`; `uq_folio_tenant_id (tenant_id, id)`; `uq_folio_scope_id (tenant_id, property_id, id)`. Application-enforced invariant: `status = 'closed'` if and only if `closed_at IS NOT NULL`; `cancelled` folios also record `closed_at`.
**Indexes:** primary key; `ix_folio_property (tenant_id, property_id, opened_at DESC)`; `ix_folio_guest (tenant_id, guest_profile_id)`; `ix_folio_reservation (tenant_id, reservation_id)`; `ix_folio_status (tenant_id, status)`.
**Relationships:** N:1 property, guest profile, optional reservation, legal entity, accounting book; 1:N authorizations, lines, payments, deposits, refunds.
**Business rules:** A folio is the running account for one stay or one external-customer sale. `legal_entity_id` and `accounting_book_id` are snapshotted when opened, so later property mapping changes do not reassign history. No currency column exists: all amounts use the tenant currency (R-07). Outstanding balance is derived, not stored: active line total minus captured payment allocations plus processed refunds. Closed folios reject new active lines.
