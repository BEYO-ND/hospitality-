# Development Roadmap

**Document ID:** DEV-01
**Status:** Planned implementation sequence after architecture sign-off. No dates are committed and no code exists yet.

The roadmap follows the dependency order of the logical models. Each phase is vertical: schema, API, authorization, events and tests together. A phase is done only when its exit criteria are demonstrated in a running environment.

---

## 1. Sequencing rules

1. Tenant isolation (RLS + server-derived context) is proven before any business module ships.
2. Identity and authorization precede every tenant-facing feature.
3. Finance is the only writer of journals and payments; other modules integrate through approved interfaces.
4. A module's stock, folio or ledger effects are implemented through their owning module, never by direct table writes.
5. Every billable event is idempotent through the outbox before usage billing is enabled.
6. No phase starts a module whose cross-module dependency is unfinished.

---

## 2. Fourteen implementation phases

### Phase 1 — Foundation and tooling

- Scope: monorepo layout, backend skeleton (FastAPI, SQLAlchemy 2, Pydantic, Alembic), frontend skeleton (React, TypeScript, Vite), local Docker Compose with PostgreSQL, configuration and secret loading, linting and test harness.
- Exit criteria: app boots; migrations run against a fresh database; CI-style local checks pass; no business tables yet.
- References: README baseline; G07 secrets flow.

### Phase 2 — Database foundation and tenancy

- Scope: logical schemas, DB-00 conventions, `tenancy.tenant`, `tenant_setting`, RLS helper functions, tenant context guard, UUID PKs, audit conventions.
- Exit criteria: cross-tenant read/write attempts fail in tests; context is never taken from the request body.
- References: DB-00, DB-01, C01, G01.

### Phase 3 — Identity, access and approvals

- Scope: global users, credentials, memberships, roles, permissions, role permissions, membership roles, invitations, sensitive-action approvals; session strategy only after R-11 is decided; scoped roles only after R-12.
- Exit criteria: invitation → membership → role → authorized request works end to end; deny-by-default tests pass.
- References: DB-03, C03, B06–B07, G02–G04, D34.

### Phase 4 — Organization and property structure

- Scope: organizations (parent-child), legal entities, business registrations, properties, departments, property↔legal-entity mapping, settings.
- Exit criteria: a tenant can be structured per R-02; mapping is effective-dated; property-bound authorization scopes work.
- References: DB-02, C02, B02–B05.

### Phase 5 — Platform catalog and SaaS billing

- Scope: plans, modules, plan modules, platform admins/settings, usage metrics, subscriptions, property/module fees, subscription changes, billing periods, usage records/summaries/adjustments, SaaS tax rules, invoices, payments and allocations.
- Exit criteria: a billable outbox event produces exactly one usage record; a monthly invoice is issued once; SaaS payments allocate correctly; no FK into hotel accounting.
- References: DB-01, DB-14, C01, C14, B01, D31–D32, H10.

### Phase 6 — PMS core

- Scope: accommodation categories/units/attributes, rate plans/versions, seasons, rates, reservation statuses and transitions, availability blocks, reservations, nightly rates and reservation changes.
- Exit criteria: the R-13 lifecycle is enforced; overlap exclusion works only for confirmed/checked-in; prices are snapshotted; `reservation.confirmed` is billable.
- References: DB-04, C04, B08–B10, D01–D05, E01–E04, F01, H01.

### Phase 7 — Guests and folios

- Scope: guest profiles, reservation guests, folios, authorizations, lines and taxes, deposits, payments, allocations and refunds.
- Exit criteria: folio balance is derived; duplicate charges are blocked; refunds require approval; no direct finance writes.
- References: DB-05, C05, B11, D06–D09, E03, F02, H02.

### Phase 8 — Restaurant and POS

- Scope: outlets, menus/sections/items/prices, meal packages and recipes, sales orders, lines, taxes, discounts, kitchen tickets, ingredient consumption, waste, payments and folio charge requests.
- Exit criteria: order completion emits one usage event; folio charge respects authorization and cap; consumption posts through Inventory.
- References: DB-06, DB-07, C06–C07, B12–B13, D10–D11, E06, F03, H03.

### Phase 9 — Inventory

- Scope: categories, UoMs/conversions, items, warehouses, locations, batches, stock movements, balances, cost layers, stock counts and reorder rules.
- Exit criteria: every quantity change is a signed movement; weighted-average valuation is correct; idempotency blocks double posting.
- References: DB-08, C08, B14, D12–D14, E07–E09, F06.

### Phase 10 — Procurement and suppliers

- Scope: suppliers/contacts, purchase requests/lines, purchase orders/lines, approvals, goods receipts/lines, supplier invoices/lines, returns, statements and payment requests.
- Exit criteria: receipt posts stock movements; three-way match gates AP; Finance executes payments and returns references.
- References: DB-09, C09, B15, D12, D15–D17, E10–E11, F07–F08, H04.

### Phase 11 — Finance and accounting

- Scope: accounting books, periods, accounts, cost centres, deposit policies, tax framework, journals/lines, AP/AR invoices, bank accounts, payments/allocations, reconciliations, budgets, assets/depreciation, consolidation and eliminations.
- Exit criteria: balanced postings into open periods only; posted rows immutable; reversals work; reconciliation enforces zero difference; interfaces from all modules post correctly.
- References: DB-11, C11, B17, D18–D21, E12, F09–F10, H05, H09.

### Phase 12 — Laundry, housekeeping and maintenance

- Scope: linen conditions/transitions/types/batches, providers/prices, jobs/lines/events, condition logs, exceptions; room status/logs, housekeeping task types/schedules/tasks, inspections/items; maintenance asset categories/assets/condition logs, requests, work orders/lines, schedules/runs.
- Exit criteria: R-21 transitions enforced; R-22 provider rules enforced; room status is authoritative and evented to PMS; repair costs and parts stay interfaces.
- References: DB-10, DB-13, C10, C13, B16, D22–D25, E05, H07–H08.

### Phase 13 — Human resources

- Scope: employees, positions, contracts, assignments, shifts/assignments, attendance, leave types/balances/requests/transactions, payroll components/compensation/runs/lines/details, expense categories/claims/lines.
- Exit criteria: no employee-to-user link; payroll posts through Finance; attendance corrections are append-only; leave balances derive from transactions.
- References: DB-12, C12, D26–D30, H06.

### Phase 14 — Notifications, integrations, reporting and hardening

- Scope: outbox dispatcher, dead letters, integration connections, webhook endpoints/deliveries, integration logs, background jobs, notification templates/notifications/deliveries, platform audit log; reporting read models; performance, backup/restore drills and security review.
- Exit criteria: retries and dead-lettering demonstrated; notifications delivered through templates; audit is append-only; restore drill passes; reporting is derived only.
- References: DB-15, C15, D33, F15, G05–G10.

---

## 3. Cross-cutting tracks

| Track | Applied in |
|---|---|
| Tenant isolation and RLS tests | Every phase from 2 onward |
| Authorization and audit | Every tenant endpoint |
| Outbox and idempotency | Every module producing events |
| Finance interface discipline | Phases 7–13 |
| Backup/restore verification | Phase 14, repeated before go-live |
| Performance and capacity | Phase 14 with real query plans |

---

## 4. Definition of done per phase

- Migrations apply forward and roll back safely on a clean database.
- API endpoints enforce permission codes and tenant context.
- Cross-tenant access tests fail closed.
- Business invariants have automated tests, including conflict paths (409).
- Events are idempotent and dead-lettering is observable.
- Documentation (`03-database`, `06-api`, diagrams) is updated when behavior changes.

---

## 5. Risks affecting sequencing

1. R-11 (session strategy) and R-12 (scoped roles) are still proposed; Phase 3 must not ship them as assumptions.
2. PostgreSQL exclusion constraints require `btree_gist`; confirm extension availability in Phase 2.
3. Finance interfaces from many modules converge in Phase 11; interface contracts should be frozen before Phase 7.
4. Reporting read models are confirmed (R-18); Phase 14 must not create operational report tables.
5. No dates or staffing estimates are given; they depend on owner decisions after sign-off.
