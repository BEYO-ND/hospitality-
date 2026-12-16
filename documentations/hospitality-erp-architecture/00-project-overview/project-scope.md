# Project Scope — Hospitality Management ERP

**Document ID:** OV-01
**Status:** Baseline from confirmed requirements
**Owner:** Architecture documentation

---

## 1. Purpose

This document fixes the boundary of the Hospitality Management ERP architecture and its documentation package. Any proposed entity, diagram, API or integration that is not justified here must be rejected or moved to a clearly marked future phase.

---

## 2. Supported business types

- Hotels
- Villas
- Resorts
- Boutique hotels
- Hotel groups
- Multiple properties under one organization
- Independent hospitality businesses

---

## 3. Organizational scope

The system supports both independent operators and groups.

| Boundary | Meaning |
|---|---|
| **Tenant** | SaaS security and subscription boundary |
| **Organization** | Business-management boundary; supports parent-child relationships |
| **Legal entity** | Accounting boundary; multiple per tenant allowed |
| **Property** | Operational boundary; multiple per tenant and organization allowed |
| **Department** | Operational subunit of a property |

Property-to-legal-entity relationships are explicit. Consolidated group financial statements and intercompany eliminations are in scope.

---

## 4. Functional scope — business modules

| ID | Module | In scope (summary) |
|---|---|---|
| A | Platform & SaaS Management | Tenants, plans, subscriptions, modules, usage, platform/tenant admins, subscription invoices/payments, platform audit |
| B | Organization Management | Profiles, groups, parents, legal entities, properties, departments, settings, registration data |
| C | User Management & Security | Users, invitations, auth, passwords, sessions, roles, permissions, RBAC, property/department access, approvals, audit |
| D | PMS | Rooms/villas/units via shared accommodation model, categories, rates, seasons, rate plans, availability, reservations, changes/cancellations, check-in/out, guest profiles, folios, deposits, payments, refunds, extra charges |
| E | Restaurant & POS | Restaurants/branches, menus, items, meal packages, versioned pricing, recipes, kitchen, orders, tickets, discounts, taxes, payments, folio charges, walk-in/takeaway/delivery/events, waste, expenses/income |
| F | Inventory | Categories, items, UOM/conversions, warehouses, locations, batches, receipts, issues, transfers, adjustments, counts, valuation, expiry, low-stock alerts |
| G | Procurement & Suppliers | Suppliers, purchase requests/approvals, POs, goods receipts, supplier invoices/payments/returns/statements, reports |
| H | Finance & Accounting | Chart of accounts, books, periods, journals/ledger, AP/AR, cash/bank, reconciliation, invoices, allocations, tax config, cost centres, budgets, fixed assets, depreciation, intercompany, consolidation, P&L, balance sheet, cash flow |
| I | Laundry Management | Native internal and outsourced laundry, providers, linen inventory/categories/quantities, collection/dispatch/return, jobs, batches, costs, damaged/missing/replacement linen, reports |
| J | Human Resources | Employees, contracts, attendance, shifts, assignments, leave, payroll, approvals, employee expenses |
| K | Housekeeping | Schedules, room/villa cleaning tasks, room status, inspections, maintenance notifications, reports |
| L | Maintenance & Assets | Asset register/categories, requests, work orders, preventive maintenance, schedules, repair costs, depreciation references, history |
| M | Reporting & Analytics | Property/organization/group reports, financial, revenue, expense, restaurant, food-cost, inventory, procurement, laundry, HR, occupancy, booking, profitability, dashboards |
| N | Notifications & Integrations | Notifications, email/SMS, internal events, webhooks, integration connections/logs, background jobs, event processing, error handling |

---

## 5. Technical scope

- **Architecture approach:** modular monolith with clear module ownership; no microservices in this blueprint.
- **API:** versioned REST with OpenAPI (`/api/v1` proposed, pending confirmation).
- **Database:** PostgreSQL logical schemas, UUID primary keys, `tenant_id` on tenant-owned tables, composite tenant-aware foreign keys, RLS plus application authorization.
- **Events:** transactional outbox with the standard event envelope; consumers idempotent.
- **Deployment:** Docker, AWS, GitHub Actions, managed PostgreSQL, S3-compatible object storage, monitoring and logging. Tenant data is routed by a per-tenant region tag (R-15).
- **Finance conventions:** single currency per tenant, a fixed calendar year with 12 monthly periods, and a generic configurable tax framework (decisions R-07, R-08 and R-09).
- **Identity:** global users with tenant memberships carrying roles and property/department scope (decision R-10).
- **Reservations:** explicit lifecycle; overlap prevention applies only to `confirmed` and `checked_in` (decision R-13).
- **Meal packages:** version history is kept but the current package is editable in place; historical orders preserve the applied snapshot (decision R-20).
- **Laundry:** linen uses explicit condition states; outsourced providers are native records with an optional Procurement supplier link for AP (decisions R-21 and R-22). No QR/RFID or external laundry platform integration.
- **SaaS billing:** hybrid model with metered business-event usage records (decision R-14).
- **Documentation:** 126 diagram sources across groups A–H, plus five editable Draw.io files, data dictionary, constraints/indexes, API/event catalogs, validation report and development roadmap.

---

## 6. Explicitly out of scope

- QR or RFID tracking of linen, laundry or any other asset.
- Love Laundry-specific systems, data, APIs or business rules.
- External laundry platform integration, unless explicitly requested later.
- Reuse of any existing laundry, hospitality or other business software as a baseline.
- Microservices, service mesh or distributed transactions at this stage.
- Hardcoded country-specific tax rates.
- Migration of data from any existing system.
- Paid tool subscriptions for diagram generation.
- Claims of validation before the actual validation command succeeds.

---

## 7. Deferred but not rejected

| Item | Treatment |
|---|---|
| FIFO inventory valuation | Future optional method; schema must not block it |
| Advanced usage-based SaaS billing variants | Deferred. Base metered-event model confirmed by R-14; revisit only via a new decision that supersedes it. |
| Multi-currency and FX | **Rejected for v1** (decision R-07, 2026-12-15). Single currency per tenant confirmed; revisit only as a later migration. |
| Additional Draw.io diagrams | Only on explicit request |

---

## 8. Change control

Scope changes must be recorded in `requirements-register.md` with a status of Confirmed, Proposed, Pending or Rejected. An assumption must never be silently promoted to a confirmed requirement. Every change that affects an existing diagram requires that diagram's source to be updated and revalidated.
