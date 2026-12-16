# Business Requirements — Confirmed Baseline

**Document ID:** OV-02
**Status:** Confirmed — taken directly from the project owner's master specification.
**Note:** Anything not confirmed is recorded in `requirements-register.md` with status Proposed, Pending or Rejected. Do not move an item into this document without an explicit decision.

---

## 1. Project identity

| ID | Requirement |
|---|---|
| BR-ID-01 | This is a completely independent Hospitality Management ERP project. |
| BR-ID-02 | No existing laundry management software, QR/RFID tracking, source code, database, API, deployment or authentication system is assumed or reused. |
| BR-ID-03 | A native hotel laundry module may exist, but no external laundry platform integration or third-party business integration unless explicitly requested. |
| BR-ID-04 | Target deployments: hotels, villas, resorts, boutique hotels, hotel groups, multi-property organizations, independent hospitality businesses. |
| BR-ID-05 | The platform must be scalable, secure, modular, maintainable and suitable for commercial SaaS. |

## 2. Organization structure

| ID | Requirement |
|---|---|
| BR-ORG-01 | Support independent hotel/villa organizations and hotel groups with multiple organizations and properties. |
| BR-ORG-02 | Hierarchy: Tenant → Organizations → Properties → Departments. |
| BR-ORG-03 | Tenant is the SaaS security and subscription boundary. |
| BR-ORG-04 | Organization is the business-management boundary and supports parent-child relationships. |
| BR-ORG-05 | Legal entity is the accounting boundary; multiple legal entities per tenant are supported. |
| BR-ORG-06 | Property is the operational boundary; multiple properties per tenant are supported. |
| BR-ORG-07 | Department is an operational subunit of a property. |
| BR-ORG-08 | The relationship between properties and legal entities must be explicit. |

## 3. Accounting

| ID | Requirement |
|---|---|
| BR-ACC-01 | Individual property accounting, organization-level reporting and consolidated group financial statements. |
| BR-ACC-02 | Intercompany transactions and separate accounting books where required. |
| BR-ACC-03 | Posted journal entries must balance. |
| BR-ACC-04 | Posted financial records must not be silently edited; corrections use reversal and adjustment records. |
| BR-ACC-05 | Closed financial periods must be protected. |
| BR-ACC-06 | Every journal entry belongs to an accounting book. |
| BR-ACC-07 | Deposits are accounted for according to the applicable accounting policy. |
| BR-ACC-08 | Tax rates are configurable; no country-specific tax rate may be hardcoded. |
| BR-ACC-09 | Consolidation supports intercompany eliminations. |
| BR-ACC-10 | Single currency per tenant (decision R-07, 2026-12-15). Amounts are stored in the tenant currency; no FX-rate tables and no external FX provider in v1. |
| BR-ACC-11 | Fixed calendar year (decision R-08, 2026-12-15): 1 January to 31 December, 12 monthly periods. Custom fiscal starts and 13-period templates are out of scope for v1. |
| BR-ACC-12 | Generic configurable tax framework only (decision R-09, 2026-12-15). Tenant-defined tax codes, rates, effective dates and compound rules; no seeded jurisdiction templates and no hardcoded rates. |

## 4. Restaurant operations

| ID | Requirement |
|---|---|
| BR-RES-01 | Hotel guest sales, external customer sales, walk-in, takeaway, delivery, events and functions. |
| BR-RES-02 | Predefined meal packages with editable prices and package version history (decision R-20, 2026-12-15): the current package is editable in place; every change appends a revision; historical orders preserve the applied price and content. |
| BR-RES-03 | Recipes and ingredients; food stock consumption; food waste; kitchen orders; restaurant expenses and income reports. |
| BR-RES-04 | Authorized hotel guests may charge restaurant purchases to their folio. |
| BR-RES-05 | External customers may pay directly without a hotel reservation. |
| BR-RES-06 | Historical orders preserve prices, discounts, taxes and recipe/package versions as they were when ordered. |

## 5. SaaS subscription model

| ID | Requirement |
|---|---|
| BR-SAS-01 | Hybrid model: base subscription, per-property fees, optional modules, usage-based charges. |
| BR-SAS-02 | SaaS subscription billing is separate from hotel guest billing and operational accounting. |
| BR-SAS-03 | Support subscription changes and module activation/deactivation. |
| BR-SAS-04 | Support property-based billing and usage records. |
| BR-SAS-05 | Billable usage is metered business events (decision R-14, 2026-12-15): one `usage_record` per event such as `reservation.confirmed`, `restaurant.order.completed` or `laundry.job.completed`, aggregated monthly by tenant, property and metric using internal outbox events. |

## 6. Laundry operations

| ID | Requirement |
|---|---|
| BR-LAU-01 | Native internal laundry and outsourced laundry services; outsourced providers are native records with an optional Procurement supplier link (decision R-22, 2026-12-15). |
| BR-LAU-02 | Linen inventory, categories, quantities and explicit condition states: `clean`, `used`, `soiled`, `damaged`, `missing`, `discarded` (decision R-21, 2026-12-15). |
| BR-LAU-03 | Linen collection, laundry dispatch and laundry receipt. |
| BR-LAU-04 | Laundry processing costs, supplier records and laundry expenses; AP/payment uses the linked supplier through Finance (decision R-22, 2026-12-15). |
| BR-LAU-05 | Damaged linen, missing linen and linen replacement records derived from condition-state changes (decision R-21, 2026-12-15). |
| BR-LAU-06 | Laundry performance/cost reports. |
| BR-LAU-07 | No QR/RFID tracking and no external laundry platform integration. |

## 7. Inventory

| ID | Requirement |
|---|---|
| BR-INV-01 | Categories, items, UOM and conversions, warehouses, storage locations, batches, receipts, issues, transfers, adjustments, counts, valuation, expiry tracking, low-stock alerts. |
| BR-INV-02 | Support food, beverages, cleaning materials, hotel supplies, linen, maintenance supplies and configurable categories. |
| BR-INV-03 | Posted stock movements are immutable; corrections use reversal or adjustment movements. |
| BR-INV-04 | Stock balances must be reconcilable to the stock ledger. |
| BR-INV-05 | Weighted-average costing initially; FIFO as an optional future method. |
| BR-INV-06 | Support batches and expiry dates where relevant. |

## 8. Reservations and guests

| ID | Requirement |
|---|---|
| BR-PMS-01 | Rooms, villas and accommodation units use a shared accommodation-unit model with specialized details. |
| BR-PMS-02 | Prevent overlapping confirmed reservations for the same accommodation unit. |
| BR-PMS-03 | Preserve booking price snapshots and the applied meal package revision snapshot (R-20). |
| BR-PMS-04 | Track reservation changes and cancellations. |
| BR-PMS-05 | Support deposits, refunds and outstanding balances. |
| BR-PMS-06 | Reservation lifecycle (decision R-13, 2026-12-15): `tentative`, `confirmed`, `checked_in`, `checked_out`, `cancelled`, `no_show`. Overlap prevention applies only to `confirmed` and `checked_in`; `tentative` holds do not block and may expire. |

## 9. Module communication

| ID | Requirement |
|---|---|
| BR-INT-01 | Restaurant requests stock movements through Inventory. |
| BR-INT-02 | Procurement creates stock receipts through Inventory. |
| BR-INT-03 | PMS sends guest charges to Finance through an approved interface. |
| BR-INT-04 | Laundry requests inventory movements through Inventory. |
| BR-INT-05 | Finance alone owns journal posting; Restaurant, Inventory and Laundry must not write directly into Finance journal tables. |
| BR-INT-06 | Reporting consumes approved read models or reporting views. |
| BR-INT-07 | Modules communicate using internal service interfaces and domain events with a transactional outbox. |
| BR-INT-08 | Event envelope fields: event_id, event_type, event_version, tenant_id, property_id (where applicable), occurred_at, aggregate_type, aggregate_id, correlation_id, payload. |
| BR-INT-09 | Consumers must be idempotent. |

## 10. Database and security

| ID | Requirement |
|---|---|
| BR-DB-01 | PostgreSQL with logical schemas: platform, tenancy, identity, organization, property, pms, guests, restaurant, inventory, procurement, laundry, finance, hr, operations, billing, integrations, audit, notifications. |
| BR-DB-02 | Tenant-owned tables use UUID primary key, tenant_id, created_at, updated_at and created_by where appropriate. |
| BR-DB-03 | Use composite tenant-aware foreign keys, indexes, unique constraints, check constraints and foreign-key constraints. |
| BR-DB-04 | Use PostgreSQL Row-Level Security plus application-level authorization. |
| BR-DB-05 | Never trust a tenant ID supplied directly by the client; backend verifies and applies tenant context to every transaction. |
| BR-DB-06 | Background jobs must preserve verified tenant context. |
| BR-DB-07 | The application database role must not bypass RLS. |
| BR-DB-08 | Authentication is not a replacement for authorization. |
| BR-DB-09 | Global user identity with tenant memberships (decision R-10, 2026-12-15). One identity per email; each membership carries roles and property/department scope. `created_by` references the global user. |

## 11. Technology baseline

| ID | Requirement |
|---|---|
| BR-TECH-01 | Frontend: React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Zustand, React Hook Form, Zod. |
| BR-TECH-02 | Backend: Python, FastAPI, SQLAlchemy 2, Pydantic, Alembic. |
| BR-TECH-03 | Database PostgreSQL; background Redis/Celery; S3-compatible storage. |
| BR-TECH-04 | REST API with OpenAPI and versioned endpoints. |
| BR-TECH-05 | Docker, AWS, GitHub Actions, managed PostgreSQL, cloud storage, monitoring and logging. |
| BR-TECH-06 | Start with a modular monolith; do not start with microservices without demonstrated need. |
| BR-TECH-07 | Per-tenant region tag (decision R-15, 2026-12-15). The tenant record carries a region code used for data routing, backup and recovery; multi-region active-passive is out of scope for v1. |

## 12. Documentation quality

| ID | Requirement |
|---|---|
| BR-DOC-01 | Every diagram has a unique ID, descriptive title and short purpose. |
| BR-DOC-02 | Consistent module names, entity names, API names and event names across all diagrams. |
| BR-DOC-03 | Standard UML notation, correct cardinalities, readable size, split where complex. |
| BR-DOC-04 | Include legends and assumptions where required; never invent relationships. |
| BR-DOC-05 | One source per diagram; deterministic local scripts render, validate and export. |
| BR-DOC-06 | Do not claim validation without a successful validation command. |
