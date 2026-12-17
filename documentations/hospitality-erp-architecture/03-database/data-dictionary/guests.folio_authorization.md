# `guests.folio_authorization`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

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

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, guest_profile_id) → guests.guest_profile(tenant_id, id)`; `module_code → platform.module(code)`; `granted_by → identity.user(id)`.
**Constraints:** `uq_folio_authorization (tenant_id, folio_id, guest_profile_id, module_code)`; `ck_authorization_dates (valid_to IS NULL OR valid_to >= valid_from)`; `ck_authorization_amount (max_amount IS NULL OR max_amount >= 0)`; `ck_authorization_status`.
**Indexes:** primary key; `ix_authorization_folio (tenant_id, folio_id)`; `ix_authorization_guest (tenant_id, guest_profile_id, status)`; `ix_authorization_module (tenant_id, module_code, status)`.
**Relationships:** N:1 folio; N:1 guest profile; N:1 module.
**Business rules:** Implements BR-RES-04: an authorized hotel guest may charge restaurant purchases to the folio. A cross-module folio line is rejected unless an active authorization covers the guest, module and posting time. Cumulative authorized active lines must not exceed `max_amount` when set. Revocation is a status change, not a delete. External-customer folios may have an authorization for the purchasing contact but do not require a reservation.
