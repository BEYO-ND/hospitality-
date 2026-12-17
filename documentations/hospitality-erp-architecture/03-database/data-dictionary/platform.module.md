# `platform.module`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `platform`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Globally unique; maps to module IDs A–N |
| `name` | `varchar(120)` | Yes | — |
| `description` | `text` | No | — |
| `is_core` | `boolean` | Yes | Core modules cannot be deactivated |

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** none.
**Constraints:** `uq_module_code (code)`.
**Indexes:** primary key.
**Relationships:** 1:N `platform.plan_module`; 1:N `tenancy.subscription_module`.
**Business rules:** Module codes must match the names used in all diagrams (A Platform and SaaS, B Organization, C Identity and Security, D PMS, E Restaurant and POS, F Inventory, G Procurement, H Finance, I Laundry, J HR, K Housekeeping, L Maintenance, M Reporting, N Notifications and Integrations).
