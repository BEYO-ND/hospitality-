# Logical Model — Platform and Tenancy (C01)

**Document ID:** DB-01
**Status:** Logical model for review. ERD C01 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.

---

## 1. `platform.plan`

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | `gen_random_uuid()` |
| `code` | `varchar(40)` | Yes | Globally unique, immutable |
| `name` | `varchar(120)` | Yes | Display name |
| `description` | `text` | No | — |
| `billing_interval` | `varchar(20)` | Yes | `monthly` or `annual` |
| `is_active` | `boolean` | Yes | Default `true` |
| `created_at` / `updated_at` | `timestamptz` | Yes | Convention |

**FKs:** none.
**Constraints:** `uq_plan_code (code)`; `ck_plan_billing_interval IN ('monthly','annual')`.
**Indexes:** primary key; `ix_plan_is_active (is_active)`.
**Relationships:** 1:N `platform.plan_module`; 1:N `tenancy.subscription`.
**Business rules:** A plan holds no global price. Amounts are negotiated on `tenancy.subscription` in the tenant currency (R-07) to avoid cross-currency pricing tables. Plan codes cannot change once published.

---

## 2. `platform.module`

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Globally unique; maps to module IDs A–N |
| `name` | `varchar(120)` | Yes | — |
| `description` | `text` | No | — |
| `is_core` | `boolean` | Yes | Core modules cannot be deactivated |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** none.
**Constraints:** `uq_module_code (code)`.
**Indexes:** primary key.
**Relationships:** 1:N `platform.plan_module`; 1:N `tenancy.subscription_module`.
**Business rules:** Module codes must match the names used in all diagrams (A Platform and SaaS, B Organization, C Identity and Security, D PMS, E Restaurant and POS, F Inventory, G Procurement, H Finance, I Laundry, J HR, K Housekeeping, L Maintenance, M Reporting, N Notifications and Integrations).

---

## 3. `platform.plan_module`

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `plan_id` | `uuid` | Yes | FK → `platform.plan.id` |
| `module_id` | `uuid` | Yes | FK → `platform.module.id` |
| `is_included` | `boolean` | Yes | Included in base plan or optional add-on |
| `sort_order` | `integer` | Yes | Default `0` |

**FKs:** `(plan_id) → platform.plan(id)`, `(module_id) → platform.module(id)`.
**Constraints:** `uq_plan_module (plan_id, module_id)`.
**Indexes:** primary key; `ix_plan_module_module (module_id)`.
**Relationships:** N:1 plan, N:1 module.
**Business rules:** A core module must have `is_included = true` for every plan. Removing a plan-module link does not disable an existing tenant subscription module; that is an explicit subscription change.

---

## 4. `platform.platform_admin`

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` (global user, R-10) |
| `status` | `varchar(20)` | Yes | `active`, `suspended` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**FKs:** user_id, created_by → `identity.user.id`.
**Constraints:** `uq_platform_admin_user (user_id)`; `ck_platform_admin_status`.
**Indexes:** primary key.
**Relationships:** N:1 global user.
**Business rules:** Platform administration is a separate role, not a tenant membership. All platform-admin actions write to `audit.platform_audit_log`, never by disabling RLS.

---

## 5. `platform.platform_setting`

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `key` | `varchar(100)` | Yes | Globally unique setting key |
| `value` | `jsonb` | Yes | Typed value with schema validation in application |
| `updated_at` | `timestamptz` | Yes | — |

**FKs:** none.
**Constraints:** `uq_platform_setting_key (key)`.
**Indexes:** primary key.
**Relationships:** none.
**Business rules:** No tenant-specific data is stored here. Secrets are never stored as plain JSON; they live in the secrets manager.

---

## 6. `platform.usage_metric`

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(60)` | Yes | Globally unique |
| `name` | `varchar(120)` | Yes | — |
| `event_type` | `varchar(120)` | Yes | Matching outbox `event_type`, e.g. `reservation.confirmed` |
| `unit` | `varchar(40)` | Yes | `event`, `night`, `order` |
| `is_billable` | `boolean` | Yes | Default `true` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** none.
**Constraints:** `uq_usage_metric_code (code)`.
**Indexes:** primary key; `ix_usage_metric_event_type (event_type)`.
**Relationships:** 1:N `billing.usage_record` (defined in C14).
**Business rules:** Only outbox events with a registered, billable metric create usage records. Metric codes must be stable because billing history references them.

---

## 7. `tenancy.tenant`

**Owner:** A Platform and SaaS · **Tenant-owned:** No — this table *is* the tenant root · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Globally unique, immutable |
| `name` | `varchar(160)` | Yes | — |
| `region_code` | `varchar(40)` | Yes | R-15; selects deployment data stack |
| `currency_code` | `char(3)` | Yes | R-07; single currency for all amounts |
| `timezone` | `varchar(80)` | Yes | Default `UTC` |
| `status` | `varchar(20)` | Yes | `trial`, `active`, `suspended`, `cancelled` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | No | FK → `identity.user.id` |

**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_tenant_code (code)`; `ck_tenant_status`; `ck_tenant_currency_code` (three uppercase letters).
**Indexes:** primary key; `ix_tenant_region (region_code)`.
**Relationships:** 1:N organizations, properties, legal entities, memberships, subscriptions.
**Business rules:** `region_code` changes require a data-migration procedure; it is not an ordinary edit. `currency_code` cannot change after any posted financial record exists. RLS context is derived from this row, never from a request body.

---

## 8. `tenancy.tenant_setting`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | FK → `tenancy.tenant.id` |
| `key` | `varchar(100)` | Yes | — |
| `value` | `jsonb` | Yes | — |

**FKs:** `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_tenant_setting (tenant_id, key)`.
**Indexes:** primary key; `ix_tenant_setting_tenant (tenant_id)`.
**Relationships:** N:1 tenant.
**Business rules:** Tenant-wide defaults only; property-specific settings belong in `property.property_setting`. No financial amounts are stored as untyped JSON.

---

## 9. `tenancy.subscription`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | FK → `tenancy.tenant.id` |
| `plan_id` | `uuid` | Yes | FK → `platform.plan.id` |
| `status` | `varchar(20)` | Yes | `trial`, `active`, `suspended`, `cancelled`, `expired` |
| `billing_interval` | `varchar(20)` | Yes | Snapshot from plan |
| `base_amount` | `numeric(18,4)` | Yes | Tenant currency (R-07) |
| `currency_code` | `char(3)` | Yes | Snapshot of tenant currency at signing |
| `start_date` | `date` | Yes | — |
| `end_date` | `date` | No | Null for open-ended |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**FKs:** tenant_id, plan_id, created_by.
**Constraints:** `uq_subscription_tenant_id (tenant_id, id)` for composite FKs; `ck_subscription_dates (end_date IS NULL OR end_date >= start_date)`; `ck_subscription_status`.
**Indexes:** primary key; partial unique `uq_subscription_active (tenant_id) WHERE status IN ('trial','active')`; `ix_subscription_plan (plan_id)`.
**Relationships:** N:1 tenant, N:1 plan, 1:N property fees, 1:N module subscriptions, 1:N changes, 1:N SaaS invoices.
**Business rules:** Exactly one active/trial subscription per tenant. SaaS invoices are issued from `billing`, never from hotel folios. Amounts are snapshots; plan price changes do not rewrite existing subscriptions.

---

## 10. `tenancy.subscription_property_fee`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `subscription_id` | `uuid` | Yes | FK → `tenancy.subscription.id` |
| `property_id` | `uuid` | Yes | Tenant-aware FK → `property.property.id` (added when that entity is specified) |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, subscription_id) → tenancy.subscription(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`.
**Constraints:** `ck_property_fee_dates`; `uq_property_fee_active (tenant_id, subscription_id, property_id, effective_from)`.
**Indexes:** primary key; `ix_property_fee_subscription (tenant_id, subscription_id)`; `ix_property_fee_property (tenant_id, property_id)`.
**Relationships:** N:1 subscription, N:1 property.
**Business rules:** One active fee per property per subscription. Deactivating a property fee is effective-dated, not a delete. A property cannot be billed twice in the same period.

---

## 11. `tenancy.subscription_module`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `subscription_id` | `uuid` | Yes | FK → subscription |
| `module_id` | `uuid` | Yes | FK → `platform.module.id` |
| `is_enabled` | `boolean` | Yes | — |
| `enabled_at` | `timestamptz` | No | — |
| `disabled_at` | `timestamptz` | No | — |
| `fee_amount` | `numeric(18,4)` | No | Optional module fee, tenant currency |

**FKs:** `(tenant_id, subscription_id)`, `module_id`.
**Constraints:** `uq_subscription_module (tenant_id, subscription_id, module_id)`; `ck_module_dates (disabled_at IS NULL OR enabled_at IS NULL OR disabled_at >= enabled_at)`.
**Indexes:** primary key; `ix_subscription_module_subscription (tenant_id, subscription_id)`.
**Relationships:** N:1 subscription, N:1 module.
**Business rules:** Core modules are always enabled. Disabling a module hides its UI/API but preserves historical data. Re-enabling creates a new state record rather than resurrecting a deleted row.

---

## 12. `tenancy.subscription_change`

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `subscription_id` | `uuid` | Yes | FK → subscription |
| `change_type` | `varchar(40)` | Yes | `plan_change`, `module_toggle`, `property_add`, `property_remove`, `status_change` |
| `from_value` | `jsonb` | No | Previous snapshot |
| `to_value` | `jsonb` | Yes | New snapshot |
| `effective_at` | `timestamptz` | Yes | — |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, subscription_id)`, `approved_by`.
**Constraints:** `ck_subscription_change_type`.
**Indexes:** primary key; `ix_subscription_change_subscription (tenant_id, subscription_id, effective_at)`.
**Relationships:** N:1 subscription.
**Business rules:** Subscription changes are append-only. The current state is derived from the latest effective change, and invoices use the snapshot that applied at billing time.

---

## 13. Review checklist for C01

- [x] Every entity has PK, FKs, required/optional fields, types, constraints, indexes, ownership, relationships and rules.
- [x] No FX or hardcoded tax tables introduced (R-07, R-09).
- [x] Region tag and single currency are on the tenant (R-15, R-07).
- [x] Global users referenced, tenant-local memberships deferred to C03 (R-10).
- [x] SaaS billing tables kept in `billing`, not here.
- [x] Cross-schema FK to `property.property` confirmed by DB-02 (`03-database/schema-definitions/organization-property.md`).
- [x] `uq_subscription_tenant_id` supports composite FKs from DB-14 billing tables.
- [ ] Entity names approved before C01 ERD is drawn.
