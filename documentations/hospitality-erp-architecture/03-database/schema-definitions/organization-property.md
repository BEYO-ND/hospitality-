# Logical Model — Organization and Property (C02)

**Document ID:** DB-02
**Status:** Logical model for review. ERD C02 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.

---

## 1. `organization.organization`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_organization_id` | `uuid` | No | Null for a root/group organization |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `organization_type` | `varchar(30)` | Yes | `group`, `company`, `operating` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**FKs:** `(tenant_id, parent_organization_id) → organization.organization(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_organization_code (tenant_id, code)`; `uq_organization_tenant_id (tenant_id, id)` for composite FK support; `ck_organization_no_self_parent (parent_organization_id <> id)`; `ck_organization_type`.
**Indexes:** primary key; `ix_organization_parent (tenant_id, parent_organization_id)`; `ix_organization_code (tenant_id, code)`.
**Relationships:** self-referencing 1:N parent-child; 1:N legal entities; 1:N properties; 1:N settings.
**Business rules:** Parent-child cycles are rejected by application logic. Group reports aggregate child organizations. An organization never spans tenants.

---

## 2. `organization.organization_setting`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | FK → organization |
| `key` | `varchar(100)` | Yes | — |
| `value` | `jsonb` | Yes | Validated by application |

**FKs:** `(tenant_id, organization_id) → organization.organization(tenant_id, id)`.
**Constraints:** `uq_organization_setting (tenant_id, organization_id, key)`.
**Indexes:** primary key; `ix_organization_setting_org (tenant_id, organization_id)`.
**Relationships:** N:1 organization.
**Business rules:** Organization defaults only. Property-specific values belong in `property.property_setting`; tenant-wide values in `tenancy.tenant_setting`.

---

## 3. `organization.legal_entity`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | FK → organization |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `legal_name` | `varchar(200)` | Yes | — |
| `registration_number` | `varchar(80)` | No | — |
| `tax_id` | `varchar(80)` | No | Tax identifier, not a rate |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `address` | `jsonb` | No | Structured address |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**FKs:** `(tenant_id, organization_id)`, `created_by`.
**Constraints:** `uq_legal_entity_code (tenant_id, code)`; `uq_legal_entity_registration (tenant_id, registration_number)`; `uq_legal_entity_tenant_id (tenant_id, id)` for composite FKs; `ck_legal_entity_status`.
**Indexes:** primary key; `ix_legal_entity_org (tenant_id, organization_id)`.
**Relationships:** N:1 organization; 1:N property mappings; 1:N business registrations; 1:N accounting books (`finance.accounting_book`, DB-11).
**Business rules:** A legal entity is the accounting boundary. Amounts use the tenant currency (R-07); no separate currency column. Tax ID is data, not a hardcoded tax regime (R-09).

---

## 4. `organization.business_registration`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → legal entity |
| `registration_type` | `varchar(40)` | Yes | e.g. `company_registration`, `tax_registration`, `license` |
| `registration_number` | `varchar(80)` | Yes | — |
| `issuing_authority` | `varchar(160)` | No | — |
| `issued_at` | `date` | No | — |
| `expires_at` | `date` | No | — |
| `document_reference` | `varchar(255)` | No | Object-storage key, not a URL |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`.
**Constraints:** `ck_registration_dates (expires_at IS NULL OR issued_at IS NULL OR expires_at >= issued_at)`; `uq_registration (tenant_id, legal_entity_id, registration_type, registration_number)`.
**Indexes:** primary key; `ix_registration_entity (tenant_id, legal_entity_id)`; `ix_registration_expiry (tenant_id, expires_at)`.
**Relationships:** N:1 legal entity.
**Business rules:** Multiple registrations per legal entity are allowed. Expiry is tracked here; no country-specific validation rules are hardcoded (R-09).

---

## 5. `property.property`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | FK → organization |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `property_type` | `varchar(30)` | Yes | `hotel`, `villa`, `resort`, `boutique`, `other` |
| `timezone` | `varchar(80)` | Yes | Default from tenant |
| `status` | `varchar(20)` | Yes | `planning`, `active`, `inactive` |
| `address` | `jsonb` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**FKs:** `(tenant_id, organization_id)`, `created_by`.
**Constraints:** `uq_property_code (tenant_id, code)`; `uq_property_tenant_id (tenant_id, id)` for composite FK support; `ck_property_type`; `ck_property_status`.
**Indexes:** primary key; `ix_property_org (tenant_id, organization_id)`; `ix_property_code (tenant_id, code)`.
**Relationships:** N:1 organization; 1:N property-legal-entity mappings; 1:N departments; 1:N settings; 1:N subscription property fees; 1:N accommodation units (C04).
**Business rules:** Region and currency are inherited from the tenant (R-15, R-07), not overridden per property. This table resolves the deferred FK in `tenancy.subscription_property_fee`. A property cannot move between tenants.

---

## 6. `property.property_legal_entity`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → property |
| `legal_entity_id` | `uuid` | Yes | FK → legal entity |
| `relationship_type` | `varchar(30)` | Yes | `owned`, `managed`, `franchised` |
| `is_primary` | `boolean` | Yes | Default `false` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`.
**Constraints:** `ck_property_legal_dates`; `uq_property_legal_active (tenant_id, property_id, legal_entity_id, effective_from)`; partial unique `uq_property_legal_primary (tenant_id, property_id) WHERE is_primary = true AND effective_to IS NULL`.
**Indexes:** primary key; `ix_property_legal_property (tenant_id, property_id)`; `ix_property_legal_entity (tenant_id, legal_entity_id)`.
**Relationships:** N:1 property, N:1 legal entity.
**Business rules:** This is the **explicit property↔legal-entity relationship** required by BR-ORG-08. It drives which accounting book and consolidation group a property posts to. Mapping changes are effective-dated, never edited in place.

---

## 7. `property.department`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → property |
| `parent_department_id` | `uuid` | No | Must belong to same property |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | — |
| `department_type` | `varchar(40)` | Yes | `front_office`, `housekeeping`, `restaurant`, `laundry`, `maintenance`, `hr`, `finance`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, parent_department_id) → property.department(tenant_id, property_id, id)`.
**Constraints:** `uq_department_code (tenant_id, property_id, code)`; `uq_department_scope_id (tenant_id, property_id, id)`; `ck_department_no_self_parent`.
**Indexes:** primary key; `ix_department_property (tenant_id, property_id)`; `ix_department_parent (tenant_id, property_id, parent_department_id)`.
**Relationships:** self-referencing 1:N within a property; N:1 property; 1:N role scopes (C03); 1:N housekeeping/maintenance tasks (C13).
**Business rules:** A child department cannot reference a parent in another property. Department is the finest authorization scope proposed in R-12.

---

## 8. `property.property_setting`

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → property |
| `key` | `varchar(100)` | Yes | — |
| `value` | `jsonb` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`.
**Constraints:** `uq_property_setting (tenant_id, property_id, key)`.
**Indexes:** primary key; `ix_property_setting_property (tenant_id, property_id)`.
**Relationships:** N:1 property.
**Business rules:** Property overrides of tenant/organization defaults. No monetary values outside tenant currency (R-07).

---

## 9. Review checklist for C02

- [x] Parent-child organizations supported by tenant-aware self FK.
- [x] Legal entities are accounting boundaries with business registrations.
- [x] Property↔legal-entity relationship explicit and effective-dated; DB-02 deferred FK resolved.
- [x] Departments scoped to one property, with same-property parent constraint.
- [x] No duplicated user/role tables in this schema (deferred to C03).
- [x] No FX tables, no hardcoded tax rules (R-07, R-09).
- [ ] Entity names approved before C02 ERD is drawn.
