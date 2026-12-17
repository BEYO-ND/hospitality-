# `guests.guest_profile`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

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

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `user_id`, `created_by → identity.user(id)`.
**Constraints:** `uq_guest_profile_user (tenant_id, user_id)`; `uq_guest_profile_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_guest_id_document (tenant_id, id_type, id_number) WHERE id_number IS NOT NULL`; `ck_guest_status`. Application-enforced invariant: `individual` requires a name, `company` requires `company_name`.
**Indexes:** primary key; `ix_guest_profile_tenant (tenant_id, status)`; `ix_guest_profile_email (tenant_id, email)`; `ix_guest_profile_phone (tenant_id, phone)`; `ix_guest_profile_user (tenant_id, user_id)`.
**Relationships:** N:1 optional global user; 1:N reservation links; 1:N folios; 1:N deposits; 1:N folio authorizations.
**Business rules:** A guest profile is a person/company record with history independent of any one reservation (glossary). It is not an authentication identity; `user_id` is optional and never grants access by itself. Email is not globally unique here because R-10's one-email rule applies to global users, not guest records. Profiles are deactivated, not deleted.
