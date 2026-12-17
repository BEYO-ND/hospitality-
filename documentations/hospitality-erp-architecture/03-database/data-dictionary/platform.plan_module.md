# `platform.plan_module`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `platform`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `plan_id` | `uuid` | Yes | FK → `platform.plan.id` |
| `module_id` | `uuid` | Yes | FK → `platform.module.id` |
| `is_included` | `boolean` | Yes | Included in base plan or optional add-on |
| `sort_order` | `integer` | Yes | Default `0` |

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** `(plan_id) → platform.plan(id)`, `(module_id) → platform.module(id)`.
**Constraints:** `uq_plan_module (plan_id, module_id)`.
**Indexes:** primary key; `ix_plan_module_module (module_id)`.
**Relationships:** N:1 plan, N:1 module.
**Business rules:** A core module must have `is_included = true` for every plan. Removing a plan-module link does not disable an existing tenant subscription module; that is an explicit subscription change.
