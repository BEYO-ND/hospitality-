# `guests.reservation_guest`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `reservation_id` | `uuid` | Yes | FK → `pms.reservation.id` |
| `guest_profile_id` | `uuid` | Yes | FK → `guests.guest_profile.id` |
| `guest_role` | `varchar(20)` | Yes | `primary`, `additional`, `child` |
| `is_folio_authorized` | `boolean` | Yes | Default `false`; resolved by `folio_authorization` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, reservation_id) → pms.reservation(tenant_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`.
**Constraints:** `uq_reservation_guest (tenant_id, reservation_id, guest_profile_id)`; `ck_reservation_guest_role`.
**Indexes:** primary key; `ix_reservation_guest_reservation (tenant_id, reservation_id)`; `ix_reservation_guest_profile (tenant_id, guest_profile_id)`.
**Relationships:** N:1 reservation; N:1 guest profile.
**Business rules:** Resolves the deferred FK in `pms.reservation`: the primary guest is also recorded here with `guest_role = 'primary'`. Additional guests do not inherit folio charging rights automatically; `is_folio_authorized` is derived from an active `guests.folio_authorization` row. A guest cannot be linked twice to the same reservation.
