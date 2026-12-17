# `inventory.category`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_category_id` | `uuid` | No | Null for a root category |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(120)` | Yes | e.g. `food`, `beverage`, `linen` |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, parent_category_id) → inventory.category(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_category_code (tenant_id, code)`; `uq_category_tenant_id (tenant_id, id)`; `ck_category_no_self_parent (parent_category_id <> id)`; `ck_category_status`.
**Indexes:** primary key; `ix_category_parent (tenant_id, parent_category_id)`; `ix_category_code (tenant_id, code)`.
**Relationships:** self-referencing 1:N parent-child; 1:N items.
**Business rules:** Categories are tenant-wide, configurable, and support food, beverages, cleaning materials, hotel supplies, linen and maintenance supplies (BR-INV-02). Parent-child cycles are rejected by application logic. No QR/RFID or laundry-specific condition logic is embedded in a category.
