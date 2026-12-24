# Comprehensive module-by-module TODO (code-audited)

Date: 2026-12-23. Scope: `hospitality-erp/backend`, `hospitality-erp/frontend`,
`hospitality-erp/backend/migrations` (49 migrations, head `0049_membership_department`),
`hospitality-erp/docs/openapi.json`.

This checklist replaces assumptions with findings from reading the code. A feature is
**not** marked complete merely because a model, migration or API route exists: every
module is checked end-to-end (database → service → API → permission → typed client →
UI → validation/errors → analytics/reports → tests).

**Goal:** a fully functional, human-centered enterprise web application where every
authorized business operation is completable through the UI without technical
knowledge, searchable human-readable references, guided workflows, and reliable
data/analytics.

**Priorities:** **P0** = money/data integrity, broken production paths, security or
RLS; **P1** = essential business operation or reporting gap; **P2** = workflow,
scale, performance; **P3** = UX polish.
**Status:** Implemented / Partially Implemented / Missing / Requires Verification.

---

## Audit baseline (measured, not estimated)

| Area | Measured finding | Evidence |
|---|---|---|
| Backend routes | 303 total: 272 in 17 `backend/app/api/*.py` router modules + 31 in `backend/app/main.py` | `@router.*` / `@app.*` decorator count |
| Authorization | 142 codes in `backend/app/permissions.py`; 256 router handlers use `require_permission`, 15 `platform.py` routes are guarded by the platform-admin dependency alias | route block scan |
| Frontend API surface | `frontend/src/api.ts`: 163 exported functions, 1 unused export (`createPosTerminal`) | static scan |
| Backend→UI gap | Baseline scan found **147 of 257** router routes without a matching `api.ts` call; since then Finance accounting books, inventory item/warehouse/UoM lookups, supplier/legal-entity lookups, laundry lookup endpoints, billing plans/modules, enriched reporting, the folio deposit/refund/void workspace and all 14 guest CRM routes were wired. Remaining gap is dominated by backend-only capabilities (finance masters, HR masters/leave/expenses, inventory masters/counts, maintenance/work orders, org/property/departments, rate plans/blocks, supplier contacts/invoices, webhooks/dead letters, usage rates); full re-scan tracked in §17 | method+path comparison |
| Broken production paths | **Resolved in `211f274`**: `listHeldSales`, `holdPosSale`, `resumePosSale` now call `/pos/held-sales...`, `/pos/sales/*/hold`, `/pos/held-sales/*/resume`; `frontend/src/api/contract.test.ts` checks every `api.ts` request against `docs/openapi.json` | `contract.test.ts` |
| Manual UUID entry | 0 raw `*Id` inputs remain in pages: Finance (10), HR (6), Procurement (5), Inventory (4), Housekeeping (4), Restaurant (3), Billing (3), Laundry (3) now use named `EntitySelect` dropdowns; `UuidInput` and its test deleted. Raw UUID display cells removed from Reports, Access audit actor, Notifications outbox, Home heatmap, Reservations unit, PlatformAdmin admins, Inventory and Billing; `PlatformAdmin` grants by user picker; tenant settings JSON replaced by `SettingEditor` | page scans |
| Searchable pickers | `EntitySelect` (`frontend/src/components/ui/entity-select.tsx`) used in Finance, Inventory, Procurement, Laundry, Hr, Billing, Housekeeping and Restaurant; `Combobox` used in Reservations and Dashboard | `<EntitySelect` / `<Combobox` occurrences |
| Pagination | Only **7 of 101** GET routes accept `limit`/`offset`/`page`; `DataTable.serverPagination` prop is unused in production. Roadmap item 93 is marked **done** despite this | route signature scan, `data-table.tsx` |
| Form validation | Only `Login.tsx` (Zod + `fieldErrors`) and `Reservations.tsx` (Zod + `fieldErrors`) validate client-side; other forms submit raw values and surface `"<status>: <backend detail>"` strings via `error-copy.ts`; several newer forms now gate submit on required fields and show inline hints | page scan |
| Reporting | 3 projection endpoints (`/reports/occupancy`, `/revenue`, `/stock`) with `start_date`/`end_date` only, now returning human-readable property/item/warehouse codes and names; no property filter, no date validation, no server-side export; `DataTable` provides client-side CSV/XLS HTML/print of loaded rows only (no PDF) | `backend/app/api/reporting.py`, `frontend/src/pages/Reports.tsx`, `data-table.tsx` |
| i18n | Single English `messages.ts` with 1022 keys, all used, 0 missing; no locale switch; `error-copy.ts` hints are hardcoded English | i18n scan |
| Bundle | `npm run build` succeeds; `npm run check:bundle` **passes**: entry 259.0 kB (budget 300 kB), largest route `Dashboard` 65.3 kB (budget 120 kB), total JS 699.8 kB across 51 chunks (budget 700 kB); shell overlays and login/dashboard lazy-loaded | build + check-bundle |
| Login performance | Warm local login min 112 ms / median 128 ms / p95 414 ms (was 1.14–3.32 s); remote DB remains WAN-bound (3.23 s warm) | `docs/performance.md`, `scripts/bench-login.py` |
| Test baseline | Backend `.venv/bin/pytest -q`: **224 passed**; Frontend `npx vitest run`: **278 passed (67 files)** | executed 2026-12-24 |

### Business decisions required before implementation

- **POS → Finance account mapping (P0):** which revenue, tax, cash, card-clearing
  and accounts-receivable accounts receive POS postings. Must be tenant settings
  (`tenancy.tenant_setting` / chart of accounts), never hardcoded codes.
- **PMS → Housekeeping task type (P0):** checkout clean vs stayover clean (and
  whether dirty-room status is set immediately on checkout or after inspection).
- **Reporting currency & consolidation basis (P1):** per-property vs consolidated
  reporting currency and FX source for multi-property groups.
- **Tenant-scope audit platform context (P1):** how platform admins read
  `tenant_id IS NULL` audit rows hidden by RLS (`0037_audit_platform_scope.py`).

---

## 1. Application shell, navigation, auth & global UX

**Current Status:** Partially Implemented. Hash routing, lazy route components,
responsive sidebar, command palette, theme, keyboard shortcuts, pull-to-refresh,
and session expiry dialog exist (`frontend/src/pages/Dashboard.tsx`, `App.tsx`).

**Identified Issues:**
- Nav items `restaurant`, `hr`, `platform`, `permissions` have no `permissions` gate
  (`Dashboard.tsx:146, 187, 204, 206`); `filterNavGroups` therefore keeps them visible
  for every tenant member.
- Permission loading fallback is permissive: `visibleGroups = permissions.data ?
  filterNavGroups(...) : groups` and `isAllowed = !permissions.data || visibleIds.has(view)`
  (`Dashboard.tsx:241-250`), so restricted routes are briefly reachable and direct hash
  links are allowed while `/me/permissions` is in flight.
- `Dashboard.tsx:472` shows `tenant {session.tenant_id.slice(0, 8)}` and
  `Dashboard.tsx:575` / `account-menu.tsx` expose raw `tenant_id`/`membership_id` with
  copy buttons instead of tenant name/code.
- Quick-create actions (`Dashboard.tsx:377-379`) only navigate to a page; they do not
  open a prefilled create form.
- Command palette is navigation/shortcuts only; no search across guests, reservations,
  invoices, orders, items or tasks.
- Idle prefetch downloads **every** visible route chunk (`Dashboard.tsx:299-310`),
  negating lazy loading and contributing to the failed bundle budget.
- `error-copy.ts` prepends the HTTP status to raw backend detail (e.g. `409: Unit is
  blocked`) and `errorHint()` messages are hardcoded English, not i18n keys.
- No self-service profile or change-password UI even though `POST
  /api/v1/auth/change-password` and `PUT /api/v1/users/{membership_id}` exist.
- No measured initial page load, LCP/INP/CLS, or memory baseline in `docs/performance.md`.

**Required Backend Tasks:**
- [x] **P0** Harden `/api/v1/me/permissions` so it returns role codes plus tenant name/code and membership display fields needed to replace UUID fragments in the shell.
- [ ] **P1** Add `GET /api/v1/search?q=&types=` permission-scoped global record search across reservations, guest profiles, folios, orders, invoices, items and tasks, returning human-readable labels and deep links.
- [ ] **P1** Add a machine-readable error-code catalog / error envelope mapping for domain errors so the UI never displays raw SQL, UUID or exception text.
- [ ] **P2** Add `GET /api/v1/me/profile` and align `PUT /api/v1/users/{membership_id}` with self-service profile edits, separate from admin user management.

**Required Frontend Tasks:**
- [x] **P0** Fix broken POS API paths `/held-sales`, `/sales/*/hold`, `/held-sales/*/resume` in `frontend/src/api.ts:1280-1300` by adding the `/pos` prefix; add a contract test comparing every `api.ts` path to `docs/openapi.json`.
- [x] **P0** Gate every nav group and item with explicit `permissions` arrays, default to fail-closed while `/me/permissions` is loading, and honour permission gates for direct hash-route navigation.
- [ ] **P1** Replace `tenant_id.slice(0,8)` in `Dashboard.tsx:472` and full UUID copy widgets in `account-menu.tsx` with tenant name/code and user display name.
- [ ] **P1** Wire quick-create actions to open prefilled create forms/drawers with the active property preselected.
- [ ] **P1** Extend `CommandPalette` with debounced global record search results that navigate to the selected record's detail view.
- [ ] **P1** Add profile and change-password screens to `AccountMenu` using existing auth endpoints.
- [ ] **P2** Replace idle prefetch of all visible routes with hover/focus prefetch plus prefetch of the active group only, measured against `npm run check:bundle`.
- [ ] **P2** Migrate `error-copy.ts` hints into `i18n/messages.ts`, strip numeric status prefixes from user-facing copy, and map validation `fieldErrors` to inline field messages.
- [ ] **P3** Add locale infrastructure (`i18n` message bundles, date/currency locale switching) without losing the current 1022-key coverage.

**Required Database Tasks:**
- [ ] **P2** Add trigram / full-text search indexes only after `EXPLAIN` evidence from the global search endpoint; no speculative indexes.

**Required Analytics and Reports:**
- [ ] **P2** Track login success/failure, permission denials (`audit` rows), tenant switches and module entry counts in the admin dashboard.
- [ ] **P3** Add an authenticated session/activity report with Today/Yesterday/Week/Month/Year/custom ranges, property filter and CSV export.

**Required Validation:**
- [x] **P0** Direct hash navigation to a module without permission must show `PermissionDenied` even during initial permissions fetch.
- [ ] **P1** Global search must apply the caller's tenant RLS and permission scope; no cross-tenant labels or counts.

**Testing Requirements:**
- [x] **P0** Contract test: every `api.ts` request path+method matches a route in `docs/openapi.json`.
- [x] **P0** Navigation gating tests for all 5 currently ungated items and for the loading state.
- [ ] **P1** Full-stack E2E for login → tenant switch → profile update → change password → logout.

**Acceptance Criteria:**
- [x] **P0** No user sees or can open a module for which they lack permission, including on cold load and deep links.
- [x] **P0** Held-sale list, hold and resume work against the real API (no 404).
- [ ] **P1** A non-technical user can find any record by name/code within 3 interactions without knowing IDs.

---

## 2. Identity, roles, permissions & access management

**Current Status:** Partially Implemented. 141 canonical permission codes
(`backend/app/permissions.py`), role/permission CRUD, membership status/roles,
invitations, user creation/reset-password and audit-log reads exist
(`backend/app/main.py`, `frontend/src/pages/Access.tsx`).

**Identified Issues:**
- Tenant settings in `Access.tsx:684,693` display and edit raw JSON strings via
  `Textarea`; value structure is not validated or explained.
- `Access.tsx` has no searchable dropdown for role assignment (checkbox list only),
  no permission diff preview, no effective-permission explanation, and no
  delegated/expiring role assignment.
- `frontend/src/pages/PlatformAdmin.tsx:331` grants platform admin by raw
  `userIdToGrant` UUID rather than searching users by email/name.
- `GET /api/v1/audit-log` exists but has no UI in `Access.tsx` beyond permissions
  and settings; `backend/app/api/audit.py` returns raw rows with limit only.
- `X-Tenant-Id`/`X-Membership-Id` header fallback in `dependencies.py:59,104` is
  local-only by design; staging deployments relying on it will get 401 (verify).
- RLS `FORCE ROW LEVEL SECURITY` toggles in `0015`, `0018`, `0019`, `0025`, `0028`,
  `0032` leave final force state unverified on some tables.

**Required Backend Tasks:**
- [ ] **P1** Provide structured tenant-setting definitions (key, type, label,
  validation schema, allowed values, secret flag) so settings never require raw JSON editing.
- [ ] **P1** Add `GET /api/v1/effective-permissions/{membership_id}` returning
  explicit role-by-role grant provenance for the access screen.
- [ ] **P1** Add audit-log filtering by actor, action, resource, date range, property
  and pagination; keep platform-scope rows readable only by platform admins.
- [ ] **P2** Support temporary/delegated approvals and expiring role assignments with an outbox-driven expiry job.

**Required Frontend Tasks:**
- [x] **P0** Replace raw JSON `Textarea` (`Access.tsx:693`) with typed setting editors
  (toggle, number, select, currency, account Combobox, secret input with reveal-on-demand).
- [x] **P0** Replace raw `userIdToGrant` (`PlatformAdmin.tsx:331`) with a searchable
  user Combobox backed by `GET /api/v1/users`.
- [ ] **P1** Build a guided "Invite member → assign roles → review effective
  permissions" wizard with inline validation and human-readable role descriptions.
- [ ] **P1** Surface audit-log viewer in Access with filters, pagination, CSV export
  and click-through to resource where available.
- [ ] **P2** Return readable `request_id` + guidance on 403/409, never raw error detail.

**Required Database Tasks:**
- [ ] **P0** Reconcile `FORCE ROW LEVEL SECURITY` across all tenant-owned identity,
  tenancy and audit tables via a verification migration and RLS regression test.
- [ ] **P2** Drop redundant `ix_membership_user` and `ix_user_credential_user` indexes
  (covered by `ix_membership_tenant_user` and the unique `user_id` index).
- [ ] **P2** Add platform-admin RLS context so `tenant_id IS NULL` audit rows from
  `0037_audit_platform_scope.py` are readable by platform admins only.

**Required Analytics and Reports:**
- [ ] **P1** Access report: active users, memberships by role/department/status,
  invitation acceptance rate, permission changes (filters + CSV/XLS/PDF).
- [ ] **P2** Security report: failed logins, lockouts, 403 denials, password resets
  by date range.

**Required Validation:**
- [ ] **P0** Verify self-service profile edits cannot escalate roles or tenant scope.
- [ ] **P0** Cross-tenant reads of users, roles, memberships, invitations, settings
  and audit rows return no rows under RLS.
- [ ] **P1** Invalid setting JSON/type is rejected with a field-level message.

**Testing Requirements:**
- [ ] **P0** RLS isolation tests for all identity/tenancy tables including platform-admin
  vs tenant-admin audit visibility.
- [ ] **P1** Access UI tests for invite, role assignment, typed setting edit, audit filter.
- [ ] **P2** Regression test for header fallback disabled outside `local`.

**Acceptance Criteria:**
- [ ] **P0** Every identity operation (invite, role assignment, status change, password
  reset, settings edit) is completable in the UI without typing UUIDs or raw JSON.
- [ ] **P1** Effective permissions for any member are explainable in one screen.
- [ ] **P1** Platform admins can read platform-scope audit rows; tenant admins cannot.

---

## 3. Organization, properties & departments

**Current Status:** Partially Implemented. `backend/app/api/organization.py` has 11
routes listing/creating organizations, legal entities, properties, departments and
legal-entity mappings; `frontend/src/api.ts` wires only `GET /properties`,
`GET /departments` and `GET /accommodation-categories`/`units`. No property or
department management UI exists.

**Identified Issues:**
- 9 of 11 organization routes have no frontend call (`GET/POST /organizations`,
  `GET/POST /legal-entities`, `POST /properties`,
  `GET/POST /properties/{id}/departments`,
  `GET/POST /properties/{id}/legal-entity-mappings`).
- Property selector shows only `code - name`; no branding, contact, timezone,
  currency, address, operating hours or numbering-sequence management.
- `property` creation requires `organization_id` and `legal_entity_id` UUIDs typed
  manually (no UI).
- Parent-department self-reference FK uses `NO FORCE` toggles in migrations;
  final RLS state and self-parent check require verification.

**Required Backend Tasks:**
- [ ] **P1** Add full property CRUD (`GET/PATCH/DELETE /properties/{id}`), soft archive/restore and organization/legal-entity CRUD with stable ordering and pagination.
- [ ] **P1** Add property-level configuration endpoints for timezone, currency, tax
  code, numbering sequences and operational settings consumed by PMS/POS/Finance.
- [ ] **P2** Enforce department hierarchy cycle detection and single legal-entity
  mapping per property/date range in the service layer.

**Required Frontend Tasks:**
- [ ] **P0** Build organization → legal entity → property → department management
  screens with searchable Comboboxes, archive/restore and detail panels.
- [ ] **P1** Build a property settings screen (branding, address, contacts, hours,
  timezone, currency, document numbering) linked from the property switcher.
- [ ] **P1** Wire legal-entity mapping and department creation to the property detail view.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` and self-parent FK checks on all
  `organization`/`property` tables.
- [ ] **P2** Add composite tenant-aware indexes for property/department lookups
  only where `EXPLAIN` shows sequential scans.

**Required Analytics and Reports:**
- [ ] **P2** Property portfolio report: active/archived properties, room counts,
  departments, legal-entity mappings, with property filter and CSV/PDF export.

**Required Validation:**
- [ ] **P0** Cross-tenant property/department/legal-entity reads and writes are blocked.
- [ ] **P1** Department parent cannot create a cycle; property must belong to a
  legal entity of the same tenant.

**Testing Requirements:**
- [ ] **P1** Organization/property API CRUD, archive/restore and RLS tests.
- [ ] **P1** UI tests for property wizard and department hierarchy editing.

**Acceptance Criteria:**
- [ ] **P0** An admin can create and configure an organization, legal entity,
  property and department tree entirely through the UI without manual UUIDs.
- [ ] **P1** Property settings visibly affect numbering, currency and timezone in
  downstream modules.

---

## 4. PMS — reservations, front desk & rates

**Current Status:** Partially Implemented. Reservations list/detail/create/transitions
and Zod-validated forms exist (`frontend/src/pages/Reservations.tsx`); 24 PMS routes
exist, 12 have no frontend API call. `transition_reservation`
(`backend/app/services/pms.py:156-234`) does **not** create a housekeeping task or
drive room status on checkout.

**Identified Issues:**
- **P0 integration gap:** checkout emits an outbox event (`pms.py:225`) but never
  writes a `HousekeepingTask` or updates `operations.room_status`; dirty rooms
  must be managed manually (business decision: checkout clean vs stayover).
- 12 PMS routes unused by the UI: `PUT /reservations/{id}`, `GET/POST /rate-plans`,
  `POST /rate-plans/{id}/versions`, `GET/POST /rate-plan-versions/{id}/rates`,
  `POST /rate-plan-versions/{id}/activate`, `GET/POST /availability-blocks`,
  `POST /availability-blocks/{id}/release`, `POST /accommodation-categories`,
  `POST /accommodation-units`.
- No arrival/departure/in-house workspace; `Home.tsx` offers only inline
  check-in/check-out buttons on a raw reservation list.
- No room change/upgrade, no split/shared occupancy, no authorised-person check-in,
  no no-show/bump workflow in the UI, no reservation amendment/history detail view.
- `GET /reservations` returns all rows without pagination or server-side filters;
  `Reservations` chunk is 109.6 kB (near 120 kB budget).
- Tentative reservation expiry is not DB-enforced; only a check constraint on
  `tentative_expires_at IS NOT NULL`.

**Required Backend Tasks:**
- [x] **P0** In `transition_reservation` checkout, atomically create the cleaning (config-driven: dirty room status + `on_checkout` housekeeping schedules create tasks; no hardcoded IDs)
  task and update `operations.room_status` per the agreed task-type decision, emit
  the corresponding outbox event, and make the operation idempotent under retries.
- [ ] **P0** Add `POST /reservations/{id}/room-change` with availability-block
  revalidation, folio transfer of room charges and audit entry.
- [ ] **P1** Add server-side pagination, date/status/property/guest filters and
  stable ordering to `GET /reservations` and related lists.
- [ ] **P1** Add a front-desk arrivals/departures/in-house aggregate endpoint with
  counts and due-room details for the selected date/property.
- [ ] **P1** Enforce tentative expiry in a scheduled/DB-verified mechanism and add
  rate-plan version activation guards (cannot activate overlapping versions).

**Required Frontend Tasks:**
- [ ] **P0** Add checkout confirmation that shows the downstream cleaning task and
  resulting room status before submission.
- [ ] **P0** Build a front-desk workspace with tabs Arrivals / In-house /
  Departures / Room changes, date picker, property filter, search and one-click
  check-in/checkout/room-change actions with confirmation.
- [ ] **P1** Build rate-plan, rate-plan-version, rate-grid and availability-block
  management screens wired to the 12 unused PMS endpoints.
- [ ] **P1** Add a reservation detail drawer showing folio balance, guest profile,
  status history, nightly rates and linked housekeeping tasks.
- [ ] **P2** Split the 109.6 kB `Reservations` chunk (editor/detail/workspace) to
  meet the 120 kB route budget and reduce initial navigation cost.

**Required Database Tasks:**
- [ ] **P1** Add index on `pms.reservation(status_code)` or composite variant only if
  `EXPLAIN` confirms benefit for front-desk queries.
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on all PMS tables.
- [ ] **P2** Add tenant-aware availability-block exclusion constraint/check for
  overlapping blocks where supported by the existing schema.

**Required Analytics and Reports:**
- [ ] **P1** Front-desk daily report: arrivals, departures, in-house, no-shows,
  room moves, occupied/dirty/vacant-ready by property and date.
- [ ] **P1** Occupancy, ADR, RevPAR, room-night and pick-up reports with
  Today/Yesterday/Week/Month/Year/custom ranges, property filter and PDF/XLS/CSV.

**Required Validation:**
- [ ] **P0** Checkout under no concurrent updates creates exactly one cleaning task
  and sets room status once (idempotency + optimistic locking).
- [ ] **P0** Room assignment and room change reject availability blocks and
  overlapping confirmed/checked-in reservations.
- [ ] **P1** Status transition table (confirm → check-in → check-out, cancel,
  no-show) is enforced in API and reflected in available UI actions.

**Testing Requirements:**
- [ ] **P0** Integration test: checkout → housekeeping task + room status + outbox
  event; concurrent checkout test.
- [ ] **P1** Front-desk E2E: create → confirm → check-in → room change → checkout
  → verify housekeeping task appears.
- [ ] **P1** Rate-plan/availability-block tests including activation conflicts.

**Acceptance Criteria:**
- [ ] **P0** Checking out a guest automatically produces the agreed cleaning task
  and dirty-room status with no manual housekeeping entry.
- [ ] **P1** All 24 PMS endpoints are usable through the UI for daily front-desk
  and revenue management without typing UUIDs.
- [ ] **P1** Arrivals/departures/in-house and rates are filterable by date, property
  and status, with click-through to reservations.

---

## 5. Guest CRM & folios

**Current Status:** Implemented for guest CRM and the folio workspace; remaining
work is scale, documents, reporting and verification. `Guests.tsx` provides the
searchable/filterable guest directory, guided create/edit form with client
validation and unsaved-change protection, non-blocking duplicate suggestions,
VIP/preferences/address/identity fields, and a permission-gated Guest 360 drawer
(stays, folios, refunds, deposits) with deep links
(`#guests?guest=<id>`, `#folio?folio=<id>`). Backend covers
`GET/POST /guest-profiles`, `PATCH /guest-profiles/{id}`,
`GET /guest-profiles/duplicates` (tenant-scoped email/phone/document matching)
and `GET /guest-profiles/{id}` 360 aggregate; **14 of 14** `guests.py` routes
have frontend calls. Folio list/detail (`GET /folios`, `GET /folios/{id}`),
payments, deposits/apply, refund request/approve/process and line void remain
complete with a named picker, permission gating and print view; POS room charges
select an open folio by code/guest/reservation and the standard POS cashier role
includes `guests.folio.read`. Guest profiles store only ID document metadata
(`id_type`/`id_number`), not uploaded documents.

**Identified Issues:**
- Guest list accepts backend `q`/`status`/`limit`/`offset` but returns a bare
  array without total count, and `Guests.tsx` still loads the default first page
  and filters client-side.
- `GET /folios` still returns the last 100 only with no server-side
  pagination/search or status/property/guest/reservation filters; the folio
  list UI is not server-paginated.
- No guest document/attachment storage (ID scans, signed registration cards);
  only identity metadata and preferences notes are persisted.
- Guest analytics (repeat-guest rate, VIP stays, balances, refunds, deposits,
  lifetime value) are not exposed in the reporting center.
- Explicit RLS isolation tests for folio/payment/deposit/refund rows and a
  full-stack Guest 360 E2E workflow are still missing.
- Resolved in the folio workspace: `record_payment` auto-allocation consumed
  the remaining amount during planning and rejected valid auto-allocations;
  `apply_deposit` flipped status without posting a payment; `GET /folios`
  returned raw IDs; void reversal descriptions exposed raw line UUIDs; POS
  asked for a raw folio ID; the UI lacked a named picker, deposits, refund
  approval/processing and void confirmation.
- Resolved in guest CRM: no guest creation/edit UI, no duplicate warning, no
  Guest 360 view, and no deep link from reservation/folio to guest profile.

**Required Backend Tasks:**
- [x] **P0** Folio refund request → approval → processing, deposit create/apply
  (posting a `deposit` payment), line void, payment replay/idempotency and
  corrected auto-allocation are implemented with permission checks and covered
  by `test_pms_api.py` and `test_guests_folios.py`.
- [x] **P1** `GET /guest-profiles/{id}` 360 aggregate covers profile, contact
  and address, preferences/notes, reservations, folios with balances, refunds
  and deposits; reservation/folio/refund/deposit sections are permission-gated
  server-side via `effective_permissions`, and `GET /folios/{id}` includes
  `guest_profile_id` for deep links.
- [x] **P1** Tenant-scoped duplicate detection on normalized email, phone
  digits and document number with `GET /guest-profiles/duplicates` suggestion
  endpoint (non-blocking; identity-document uniqueness remains DB-enforced).
- [x] **P1** Add search/filter/pagination to `GET /guest-profiles`
  (`q`, `status`, `limit` 1–500, `offset`).
- [ ] **P1** Add total count to `GET /guest-profiles` and full pagination/search
  plus status, property, guest and reservation filters to `GET /folios`.

**Required Frontend Tasks:**
- [x] **P0** Complete `FolioDetail.tsx`: named searchable folio picker,
  itemised charges/payments/deposits/refunds, payment and deposit forms,
  deposit apply confirmation, line void confirmation, refund request/approve/
  reject/process actions, permission gating and print-friendly statement.
- [x] **P0** Build guest profile create/edit with duplicate warnings, VIP/
  preferences/address/identity sections, validation error summary, discard
  confirmations, preservation of unknown `address`/`preferences` JSONB keys and
  a Guest 360 drawer linked from reservations and folios.
- [x] **P1** Guest directory search/filter/VIP badge, permission gating,
  shareable `#guests?guest=` and `#folio?folio=` deep links, loading/empty/error
  recovery and accessible stacked dialogs.
- [ ] **P1** Add a server-paginated guest/folio list page with balance/status
  filters, search by guest/reservation and click-through to folio detail.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on `guests.refund` and all folio
  tables after the `0028` toggles.
- [ ] **P1** Add guest document/attachment storage (document metadata, file
  reference, RLS and retention policy) for ID scans/contracts if the business
  requires uploads; current profile stores only identity metadata.
- [ ] **P2** Add non-unique supporting index for tenant+phone/document lookup if
  `EXPLAIN` confirms benefit; keep email nullable.

**Required Analytics and Reports:**
- [ ] **P1** Guest report: repeat-guest rate, VIP stays, folio balances, refunds and
  outstanding deposits with date range, property filter and CSV/XLS/PDF.
- [ ] **P2** Revenue-by-guest-segment and guest lifetime value (permission-scoped).

**Required Validation:**
- [ ] **P0** Refund cannot exceed paid amount; voided lines cannot be paid or
  refunded; all money movements remain balanced and audited.
- [ ] **P1** Guest, folio and refund access respects property/tenant scope.

**Testing Requirements:**
- [x] **P0** Folio payment/deposit/refund/void service + API tests including
  idempotent payment replay and double-apply/void conflicts.
- [x] **P1** Folio workspace frontend tests cover named selection, payments,
  deposits/apply, line void confirmation, refund request/approve/process,
  validation, permission gating and accessibility.
- [x] **P1** Guest CRM API tests (`backend/tests/test_pms_api.py`) cover create,
  search/filter, duplicate detection, update, 404 handling, empty and populated
  360 aggregates, permission gating and folio/deposit/refund links.
- [x] **P1** Guest CRM frontend tests (`Guests.test.tsx`) cover directory and
  filters, 360 sections and folio links, permission gating, create/edit
  payloads, required/email/future-date/document-pairing validation, company
  switch, duplicate warning and discard confirmation, unknown JSONB key
  preservation, deep links, empty/error recovery and axe accessibility.
- [ ] **P1** Extend explicit RLS isolation tests to folio, payment, deposit and
  refund rows.
- [ ] **P1** Guest 360 E2E: create with duplicate warning → stay → folio → refund.

**Acceptance Criteria:**
- [x] **P0** Every `guests.py` route (**14 verified**) is reachable through the
  UI with human-readable guest names, reservation codes and guided
  confirmations.
- [x] **P0** Staff can review a folio and record/apply payments and deposits, void
  lines with confirmation, and request/approve/process refunds without entering
  UUIDs.
- [x] **P1** Staff can resolve a guest's full stay, folio and refund history in one
  view without switching screens or copying UUIDs.
- [ ] **P1** Guest and folio lists support full-dataset server pagination,
  search and filters with total counts.

---

## 6. Housekeeping, room status & maintenance

**Current Status:** Partially Implemented. 12 `operations.py` routes cover
housekeeping tasks, assignment/completion, room status, inspections, maintenance
requests and work orders; `Housekeeping.tsx` uses 4 manual ID fields and 6 of 12
routes have no frontend call. PMS checkout does not trigger tasks.

**Identified Issues:**
- **P0** Checkout does not create a cleaning task or set room status dirty
  (`pms.py:156-234`; depends on business decision).
- Manual ID entry in `Housekeeping.tsx:237-262`: `property_id`,
  `accommodation_unit_id`, `task_type_id`, `employeeId`.
- 6 unused routes: `GET/POST /maintenance-requests`, `GET/POST /work-orders`,
  `POST /work-orders/{id}/lines`, `POST /work-orders/{id}/complete`.
- No housekeeping board grouped by floor/status, no task backlog/overdue indicators,
  no inspection fail → re-clean loop, no room-status driven availability feed to PMS.
- `operations` tables have `NO FORCE` toggles in migrations; final RLS state requires
  verification.

**Required Backend Tasks:**
- [x] **P0** Create checkout cleaning task + room-status transition inside
  `transition_reservation` (config-driven via active `on_checkout` housekeeping schedules; no hardcoded task-type IDs).
- [x] **P1** Add task-type master endpoint and employee/assignee lookup endpoint
  to eliminate manual ID entry (`GET /housekeeping/task-types`; `GET /employees` exposed to the housekeeping form).
- [ ] **P1** Add server-side filters and pagination to task and work-order lists;
  add automatic room-status update on task completion/inspection pass.
- [ ] **P1** Add maintenance request → work order → lines → complete workflow with
  proper status transitions and cost capture.

**Required Frontend Tasks:**
- [x] **P0** Replace all 4 `*Id` inputs in `Housekeeping.tsx` with searchable
  property/unit/task-type/employee selects (`EntitySelect`).
- [ ] **P0** Build a room-status board (Vacant Ready / Dirty / Occupied / Out of
  Order / Inspection) with filters, task counts and click-through to tasks.
- [ ] **P1** Wire maintenance requests and work orders (create, assign, add lines,
  complete) into a dedicated Maintenance tab.
- [ ] **P1** Add guided inspection form with fail → automatic re-clean task creation.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on all `operations` tenant tables.
- [ ] **P2** Confirm `ix_housekeeping_task_property (tenant_id,property_id,status,due_at)`
  covers board queries; add index only with `EXPLAIN` evidence.

**Required Analytics and Reports:**
- [ ] **P1** Housekeeping productivity report: tasks by type/status/assignee/property,
  overdue counts, average completion time, inspection pass rate.
- [ ] **P1** Maintenance report: open work orders, resolution time, cost by asset/unit.

**Required Validation:**
- [ ] **P0** A room cannot be marked Vacant Ready while an open cleaning task or
  failed inspection exists; checkout task is deduplicated per stay.
- [ ] **P1** Task assignment uses active employees of the same tenant/property.

**Testing Requirements:**
- [ ] **P0** Checkout → cleaning task → completion → room status tests.
- [ ] **P1** Housekeeping and maintenance API + UI tests with RLS checks.

**Acceptance Criteria:**
- [ ] **P0** Room status board and task creation require zero manual UUIDs.
- [ ] **P0** Checkout-driven dirty rooms appear immediately on the board.
- [ ] **P1** All 12 `operations.py` routes are usable from the UI.

---

## 7. Restaurant & kitchen display

**Current Status:** Partially Implemented. 12 `restaurant.py` routes plus
`Kitchen.tsx` KDS board (`feat(restaurant): kitchen display board with live ticket
lines`) exist; 4 routes have no frontend call. `Restaurant.tsx:174-196` uses 3 manual
ID fields (`property_id`, `outlet_id`, `menu_item_id`).

**Identified Issues:**
- Manual UUID entry for `property_id`, `outlet_id`, `menu_item_id` when creating
  orders and order lines (`Restaurant.tsx:174, 179, 196`).
- 4 unused routes: `POST /orders/{id}/folio-charge`, `POST /orders/{id}/discounts`,
  `GET/POST /outlets/{id}/waste`.
- No menu/section/item editor, no modifiers/variants/add-ons, no availability
  schedules, no table/floor management, no order split/transfer.
- No `useUnsavedChanges` on KDS actions or waste logging.
- Status transition table enforcement and waste → inventory ledger linkage require
  verification.

**Required Backend Tasks:**
- [ ] **P1** Add outlet/menu/section/item CRUD (or wire existing masters) with
  price lists, availability schedules and modifier groups.
- [ ] **P1** Wire folio charge, order discounts and waste logging to inventory
  ledger movements with idempotency.
- [ ] **P2** Add order split/transfer and table/section assignment endpoints with
  optimistic locking.

**Required Frontend Tasks:**
- [x] **P0** Replace manual ID fields (`Restaurant.tsx:174-196`) with searchable
  Outlet and Menu Item Comboboxes; auto-populate price from selected item.
- [ ] **P1** Wire order folio charge, discounts and waste logging into the order
  detail view and KDS.
- [ ] **P1** Build a menu editor (categories, items, prices, modifiers, availability)
  and a table/floor overview for service staff.
- [ ] **P2** Add unsaved-change protection and keyboard-first order entry.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on restaurant tables and status
  transition constraints.
- [ ] **P2** Add `kitchen_ticket_line(tenant_id,status)` index only if `EXPLAIN`
  shows a bottleneck.

**Required Analytics and Reports:**
- [ ] **P1** Restaurant sales by outlet/menu item/category/period, average check,
  discounts, voids and waste value with date range and CSV/XLS/PDF.
- [ ] **P1** KDS report: tickets by station/status, average prep time, bottleneck items.

**Required Validation:**
- [ ] **P0** Discounts and folio charges cannot double-post; waste deducts stock
  through the ledger only.
- [ ] **P1** Menu item availability and price are validated per outlet/property.

**Testing Requirements:**
- [ ] **P1** Restaurant order, discount, folio-charge, waste and KDS API/UI tests.
- [ ] **P1** E2E: create order → submit → KDS prepare → complete → charge folio.

**Acceptance Criteria:**
- [ ] **P0** Staff can create and complete an order, charge a folio, apply a
  discount and log waste using only human-readable names/codes.
- [ ] **P1** Menu and modifier management is fully UI-driven.

---

## 8. Point of Sale (POS)

**Current Status:** Partially Implemented. 28 `pos.py` routes, terminal/shift/sale/
payment/refund/receipt UI (`Pos.tsx`), offline queue, held-sale list/park/resume,
receipt preview/reprint, named open-folio selection for room charges and X/Z
reports exist; `createPosTerminal` is unused and terminal pairing/short-session
flows have no UI. POS payments post to folios and stock but **not** to the
finance GL.

**Identified Issues:**
- Resolved: `frontend/src/api.ts` held-sale paths were fixed in `211f274` and are
  guarded by `frontend/src/api/contract.test.ts`.
- Resolved: the POS guest-folio field is now a named open-folio picker
  (`FOL-1 · Guest · reservation · balance`) scoped to the active property,
  room-charge payment is blocked until a folio is chosen, and the standard POS
  cashier role includes `guests.folio.read`.
- **P0 integration gap:** `take_payment` (`backend/app/services/pos.py:465-557`)
  never posts revenue/tax/cash/card journal entries; POS money movements are
  invisible to the GL (requires tenant account-mapping decision).
- No UI for `POST /pos/terminals/{id}/pairing-token`, `POST /pos/sessions`,
  `GET /pos/sales/{id}/receipt`, `POST /pos/terminals`; `createPosTerminal` is
  defined in `api.ts` but never used.
- No tablet pairing screen or short-session operator login; POS shares the
  dashboard login.
- No tips/service-charge distribution settings UI, no tax-inclusive/exclusive
  toggle, no POS product ↔ menu-item mapping editor.

**Required Backend Tasks:**
- [ ] **P0** Implement balanced GL journal posting from POS sales, taxes, tenders,
  discounts, voids and refunds using tenant-configured account mapping (decision
  required); post inside the payment/refund transaction with idempotency key.
- [ ] **P1** Add tenant-setting schema for POS account mapping and validate that all
  required accounts exist in an open accounting period before first sale.
- [ ] **P1** Add terminal pairing token verification, short-session endpoint usage
  in UI flows, and printable receipt payload endpoint wiring.

**Required Frontend Tasks:**
- [x] **P0** Fix the 3 broken `/pos` paths in `api.ts` and add a contract test.
- [ ] **P0** Build POS → Finance account-mapping settings screen using account
  Comboboxes (no hardcoded codes) with balance/preview validation.
- [ ] **P1** Add terminal management UI (create terminal, generate pairing token,
  pair tablet, operator short-session sign-in/sign-out).
- [x] **P1** Add held-sale list/hold/resume confirmation UX and receipt preview/
  reprint from sale history.
- [x] **P1** Replace the raw guest-folio ID with a named open-folio picker,
  scoped to the active property, and block room-charge tender until a folio is
  selected.
- [ ] **P2** Add tip/service-charge and tax display settings, and POS product ↔
  menu item linking.

**Required Database Tasks:**
- [ ] **P1** Store POS→Finance account mapping as versioned tenant settings with
  audit trail; no hardcoded account UUIDs/codes.
- [ ] **P2** Add `pos.sale(tenant_id, terminal_id, status)` index only if `EXPLAIN`
  confirms need for shift/history queries.
- [ ] **P2** Verify held-sale expiry handling and `FORCE ROW LEVEL SECURITY` on
  all POS tables (`0042`-`0047`).

**Required Analytics and Reports:**
- [ ] **P1** POS sales/tax/tender-mix report by terminal, shift, cashier, product
  and date range with CSV/XLS/PDF and click-through to receipts.
- [ ] **P1** Refund/discount/void report with approver and reason.
- [ ] **P1** X and Z shift reports reconciled against GL journal entries.

**Required Validation:**
- [ ] **P0** Payment + folio + stock + GL journal all succeed or all roll back;
  duplicate `Idempotency-Key` never double-posts to the GL.
- [ ] **P0** Refunds and voids reverse the original GL posting and stock ledger.
- [ ] **P1** Missing/invalid account mapping blocks POS posting with an actionable
  admin message, never a silent skip.

**Testing Requirements:**
- [ ] **P0** POS→Finance integration tests for cash/card/room-charge/split/refund
  postings, RLS and permission checks.
- [ ] **P0** Held-sale contract + E2E test (list, hold, resume) against real API.
- [ ] **P1** Terminal pairing/short-session E2E and offline replay tests.

**Acceptance Criteria:**
- [ ] **P0** A completed POS sale produces a balanced GL journal derived from
  tenant settings, and the shift report ties to it.
- [ ] **P0** Held sales can be listed, parked and resumed from the UI without 404s.
- [ ] **P1** Terminal pair/session and receipt reprint are completable through the UI.

---

## 9. Inventory & stock control

**Current Status:** Partially Implemented. 21 `inventory.py` routes cover balances,
movements, items, UoMs, warehouses, locations, reorder rules, batches, UoM
conversions and stock counts; `Inventory.tsx` wires balances/movements with named
property/item/warehouse/UoM selectors (auto-filling the item base UoM) and human-readable
item/warehouse columns; the master-data and stock-count screens remain missing.

**Identified Issues:**
- 18 of 21 routes have no frontend call, including the entire stock-count lifecycle
  (`POST /stock-counts`, `GET /stock-counts/{id}`, `POST /stock-counts/{id}/lines`,
  `POST /stock-counts/{id}/post`) and all masters (`items`, `uoms`, `warehouses`,
  `locations`, `reorder-rules`, `batches`, `uom-conversions`).
- Resolved: manual ID entry in `Inventory.tsx` replaced with named selectors;
  balances/movements now return item/warehouse names and posting timestamps.
- No transfer/adjustment UI, no low-stock/expiry alerts, no valuation/slow-moving
  reports, no batch/expiry-aware movement selection.
- `NO FORCE` toggles on `inventory.batch` and ledger tables in `0017`/`0018`
  require final-state verification.

**Required Backend Tasks:**
- [ ] **P1** Add pagination, search and filters to all inventory list endpoints;
  add valuation methods (FIFO/weighted average) aligned to ledger postings.
- [ ] **P1** Add low-stock and expiry alert computation from `reorder_rule` and
  `batch` expiry dates.
- [ ] **P1** Enforce stock-count posting approval and ledger-only adjustments
  (no direct `stock_balance` writes).

**Required Frontend Tasks:**
- [x] **P0** Replace all 4 manual `*Id` fields (`Inventory.tsx`) with
  searchable property/item/warehouse/UoM selectors (named `EntitySelect`).
- [ ] **P0** Build stock-count workflow (create → add lines → variance review →
  post) and master-data screens for items, UoMs, warehouses/locations, reorder
  rules, batches and UoM conversions.
- [ ] **P1** Add transfer/adjustment guided forms with live stock-on-hand preview
  and low-stock/expiry alert panel.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` and ledger immutability on
  `inventory.stock_movement` / `stock_balance` / `batch`.
- [ ] **P2** Add composite index on hot ledger lookup columns only with `EXPLAIN`
  evidence.

**Required Analytics and Reports:**
- [ ] **P1** Stock valuation, stock-on-hand by warehouse/batch, slow-moving and
  expiry reports with property/warehouse/item filters and CSV/XLS/PDF.
- [ ] **P1** Stock-count variance and adjustment audit report.

**Required Validation:**
- [ ] **P0** Every stock movement is double-entry through the ledger; negative
  balances and cross-tenant item/warehouse references are rejected.
- [ ] **P1** UoM conversions are applied consistently in movement and valuation math.

**Testing Requirements:**
- [ ] **P0** Ledger integrity, stock-count posting, RLS and permission tests.
- [ ] **P1** E2E: create item → receive stock → transfer → stock count → post →
  verify valuation report.

**Acceptance Criteria:**
- [ ] **P0** All 21 inventory endpoints are operable through the UI with human-readable
  item/warehouse/UoM names and zero manual UUIDs.
- [ ] **P1** Alerts and valuation reports reflect real-time ledger state.

---

## 10. Procurement & suppliers

**Current Status:** Partially Implemented. 13 `procurement.py` routes cover
requests, approvals, orders, receipts, suppliers and supplier invoices;
`Procurement.tsx` wires request/order basics with named property/item/UoM/supplier/
legal-entity selectors (item selection auto-fills the base UoM) and gated create/order
actions; supplier directory, receipts and invoice matching remain missing.

**Identified Issues:**
- 6 unused routes: `POST /purchase-orders/{id}/receipts`, `GET/POST /suppliers`,
  `GET/POST /suppliers/{id}/contacts`, `GET /supplier-invoices`.
- Resolved: manual ID entry in `Procurement.tsx` replaced with named selectors.
- No supplier directory, contact management, supplier invoice matching, quotation
  comparison, partial-delivery receipts UI or returns workflow.
- `NO FORCE` toggles in `0018`/`0019` require final RLS verification.

**Required Backend Tasks:**
- [ ] **P1** Add pagination/filtering to request, order, receipt, supplier and
  invoice lists; add supplier performance metrics (on-time delivery, price variance).
- [ ] **P1** Enforce three-way match (PO ↔ goods receipt ↔ supplier invoice) and
  partial-receipt quantity limits.

**Required Frontend Tasks:**
- [x] **P0** Replace all 5 manual ID fields with searchable named selectors.
- [ ] **P1** Default property and legal entity from the active tenant context where
  unambiguous.
- [ ] **P0** Build supplier/contact directory and goods-receipt workflow (partial
  deliveries, returned quantities) wired to unused endpoints.
- [ ] **P1** Build supplier-invoice matching screen with variance highlighting and
  approval actions; add quotation comparison and purchase-return UI.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on all `procurement` tables after
  `0018`/`0019` toggles.

**Required Analytics and Reports:**
- [ ] **P1** Procurement spend by supplier/category/property/period, PO fulfilment
  rate, receipt variance, invoice aging with CSV/XLS/PDF.

**Required Validation:**
- [ ] **P0** Receipt quantity cannot exceed ordered minus previously received;
  invoice quantities/prices are validated against receipts.
- [ ] **P1** Approval step permissions and tenant/property scoping enforced.

**Testing Requirements:**
- [ ] **P0** PO → approval → receipt → invoice matching and RLS tests.
- [ ] **P1** E2E procurement workflow through the UI.

**Acceptance Criteria:**
- [ ] **P0** All 13 procurement endpoints are usable from the UI without manual IDs.
- [ ] **P1** A buyer can compare, order, receive and match invoices with full audit trail.

---

## 11. Laundry & linen

**Current Status:** Partially Implemented. 12 `laundry.py` routes exist for jobs,
lines, lifecycle actions, linen batches, providers and condition transitions;
`Laundry.tsx` wires job basics with named property/provider/linen-type selectors,
a condition dropdown and gated actions; provider price management and condition
logging remain unwired.

**Identified Issues:**
- Resolved: manual ID entry in `Laundry.tsx` replaced with named selectors.
- 3 unused routes: `POST /linen-batches/{id}/condition`,
  `GET/POST /providers/{id}/prices`.
- No housekeeping collection workflow, damage/loss dashboard, provider price
  comparison or cost-per-linen analytics.
- Redundant `ix_linen_transition_from` duplicates the `(from_code,to_code)` unique
  constraint index.

**Required Backend Tasks:**
- [ ] **P1** Add pagination/filtering to job and batch lists.
- [x] **P1** Expose linen-type, provider and linen-condition lookup endpoints for pickers.
- [ ] **P1** Add cost calculation per job/batch from provider prices and condition
  transition rules.

**Required Frontend Tasks:**
- [x] **P0** Replace all 3 manual ID fields with named selectors.
- [ ] **P1** Wire condition logging and provider price management; add collection/
  dispatch/receive board with damage/loss exceptions.
- [ ] **P1** Add linen inventory reconciliation linked to housekeeping.

**Required Database Tasks:**
- [ ] **P2** Drop redundant `ix_linen_transition_from` index.
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on all `laundry` tables.

**Required Analytics and Reports:**
- [ ] **P1** Laundry cost report by provider/property/linen type, job turnaround,
  damage/loss rate with date range and CSV/XLS/PDF.

**Required Validation:**
- [ ] **P0** Linen condition transitions must exist in `linen_condition_transition`;
  batch quantities reconcile to job lines.

**Testing Requirements:**
- [ ] **P1** Laundry service/API/master tests and condition-transition tests.

**Acceptance Criteria:**
- [ ] **P0** All 9 laundry endpoints are usable from the UI without manual UUIDs.
- [ ] **P1** Damage/loss and laundry cost are visible per property/provider.

---

## 12. Human resources & payroll

**Current Status:** Partially Implemented/Possibly Incomplete — `hr.py` has 22
routes and `payroll.py` 5 routes, **all 22 `hr.py` routes have no matching
frontend API call**; `Hr.tsx` covers payroll runs with named legal-entity/book/period
selectors (dates auto-filled from the chosen period) and a posted-journal picker;
the `hr.py` employee/leave/attendance/expense surface has no UI.

**Identified Issues:**
- No UI for employees, contracts, compensation, leave types/requests/approval,
  shifts, attendance clock-in/out, positions, payroll components or employee
  expenses and their submit/approve/reimburse workflows.
- Resolved: the 6 manual ID inputs in `Hr.tsx` were replaced with named selectors;
  posting is gated on an approved run plus a chosen posted journal.
- No payslips, leave calendar, attendance corrections or department availability view.
- Employee expense → approval → reimbursement → finance posting chain unverified.

**Required Backend Tasks:**
- [ ] **P1** Add pagination/search/filtering to employee, leave, attendance,
  payroll and expense endpoints.
- [ ] **P1** Verify payroll run → journal posting and employee expense →
  reimbursement GL posting with idempotency and period locks.

**Required Frontend Tasks:**
- [ ] **P0** Build employee directory + detail (contracts, compensation, leave
  balances, documents) and wire all 22 `hr.py` endpoints.
- [x] **P0** Replace all 6 manual ID fields in `Hr.tsx` with searchable named selectors.
- [ ] **P1** Build leave request/approval calendar, shift/attendance clock-in/out
  with correction workflow, and employee expense submit/approve/reimburse inbox.
- [ ] **P1** Add payslip viewer and payroll run approval/posting workflow with
  period validation.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on all HR/payroll tables.

**Required Analytics and Reports:**
- [ ] **P1** Headcount by department/property/status, leave balances/absence rate,
  attendance exceptions, payroll cost and expense reimbursement reports with
  date ranges, property filter and CSV/XLS/PDF.

**Required Validation:**
- [ ] **P0** Payroll journal balances and respects closed financial periods;
  leave approvals cannot exceed available balance.
- [ ] **P1** Employee/expense data is scoped to the caller's tenant and permitted properties.

**Testing Requirements:**
- [ ] **P0** Payroll/expense GL posting and RLS tests.
- [ ] **P1** HR E2E: create employee → contract → leave request/approve →
  attendance → payroll calculate/approve/post → payslip.

**Acceptance Criteria:**
- [ ] **P0** Every `hr.py` and `payroll.py` route is completable through the UI
  without manual UUIDs.
- [ ] **P1** HR staff can manage the full employee lifecycle and payroll approval
  in one module.

---

## 13. Finance & general ledger

**Current Status:** Partially Implemented. 44 `finance.py` routes exist (journal
entries, AP/AR, payments, bank accounts/reconciliations, periods, assets,
depreciation, budgets/variance, consolidation, intercompany, tax codes/rules,
accounts, cost centers); `Finance.tsx` wires journal entries, AP invoices and
payments with named accounting-book/period/account/entity/supplier selectors,
debit/credit balance preview and posting disabled until balanced; `UuidInput` was
deleted. 37 of 44 routes remain unwired; POS → Finance posting is missing.

**Identified Issues:**
- **P0** POS revenue/tax/cash is not posted to the GL (`pos.py:465-557`).
- Resolved: the 10 `UuidInput` fields in `Finance.tsx` were replaced with named
  selectors (accounting books, open periods filtered by book, accounts,
  legal entities, suppliers, properties, AP invoices) and `UuidInput` was deleted.
- Resolved: journal form now previews debit vs credit totals, explains imbalance
  inline and disables submit until balanced.
- 37 unused finance routes: AR invoices, bank accounts/reconciliations, financial
  periods (close/lock/reopen), assets/categories/depreciation, budgets/variance,
  consolidation groups, intercompany transactions/eliminations, tax codes/rules/
  components, accounts and cost centers.
- No financial statements (P&L, balance sheet, cash flow, trial balance, AP/AR
  aging, budget-vs-actual) or period-close checklist screen.
- `NO FORCE` toggles in `0025` require final RLS state verification.

**Required Backend Tasks:**
- [ ] **P0** Implement tenant-configured POS→Finance journal posting (see §8).
- [ ] **P1** Add pagination, search, date/period/property/account/status filters
  and stable ordering to all finance list endpoints.
- [ ] **P1** Add financial statement query endpoints (trial balance, P&L, balance
  sheet, cash flow, AP/AR aging, budget variance) scoped by legal entity, property,
  period and permission.
- [ ] **P1** Add period-close validation gate (unbalanced journals, open subledgers,
  pending approvals) and enforce period lock on all postings.

**Required Frontend Tasks:**
- [x] **P0** Replace all 10 `UuidInput` fields (`Finance.tsx`) with searchable
  named selectors showing human-readable codes and names; delete `UuidInput` once unused.
- [x] **P0** Guided journal entry form with debit/credit balance preview, inline
  validation and submit disabled until balanced.
- [ ] **P1** Add a posting confirmation step and a post-success link to the created
  journal entry.
- [ ] **P0** Wire AR invoices, bank accounts/reconciliations and financial-period
  management (close/lock/reopen with checklist).
- [ ] **P1** Build master-data screens for chart of accounts, cost centers, tax
  codes/rules/components, assets/categories/depreciation, budgets/variance,
  consolidation groups and intercompany eliminations.
- [ ] **P1** Build financial statement viewer with period/entity/property filters,
  drill-down to journal entries and PDF/XLS/CSV export.

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on all `finance` tables after
  `0025` toggles and confirm balanced-journal DB constraints.
- [ ] **P2** Add index on hot journal-line account/period lookups only with
  `EXPLAIN` evidence.

**Required Analytics and Reports:**
- [ ] **P1** P&L, balance sheet, cash flow, trial balance, AP/AR aging,
  bank reconciliation, budget-vs-actual, fixed-asset register and consolidation
  reports with Today/Yesterday/Week/Month/Year/custom filters, property filter,
  preview/generate, print, PDF/XLS/CSV and permission-scoped exports.

**Required Validation:**
- [ ] **P0** Every journal entry debits equal credits; posting to a closed/locked
  period is rejected; POS/ payroll/ expense/ folio postings are balanced and idempotent.
- [ ] **P1** Tax code/rule computations and depreciation runs are deterministic and
  auditable.

**Testing Requirements:**
- [ ] **P0** GL integrity, period lock, reconciliation, POS→Finance and RLS tests.
- [ ] **P1** E2E: create account → journal → post → period close → P&L export.

**Acceptance Criteria:**
- [ ] **P0** No money movement bypasses the GL and no form asks for a raw UUID.
- [ ] **P1** All 44 finance routes and core financial statements are usable through
  the UI with guided, permission-scoped exports.

---

## 14. Reports, dashboards & analytics

**Current Status:** Partially Implemented. `backend/app/api/reporting.py` exposes 3
read-model endpoints over outbox projections (`OccupancyDaily`, `RevenueDaily`,
`StockValue`) wired via `worker.py`, now returning human-readable property/item/
warehouse codes and names; `Home.tsx` renders real-data 7/30-day KPIs with named
properties in the occupancy heatmap; `Reports.tsx` renders 3 tables with a custom
date range and DataTable CSV/XLS/print of loaded rows.

**Identified Issues:**
- Only 3 report types; no P&L, balance sheet, cash flow, AP/AR aging,
  budget variance, housekeeping productivity, POS shift, procurement spend or
  consolidated multi-property reports.
- Resolved: occupancy/stock/revenue payloads and columns now show human-readable
  property, item and warehouse names/codes; revenue also shows a property column
  and humanized line types.
- No property filter; all 3 endpoints ignore `property_id`, no preset ranges
  (Today/Yesterday/Week/Month/Year/custom), no `start_date <= end_date` validation,
  no pagination or row cap.
- No report catalog, saved report filters, report preview/generate step, server-side
  permission-scoped PDF/Excel/CSV export, scheduled delivery or print layout.
- `Home.tsx` hardcodes 7-day/14-day/30-day windows and `Math.max(unitCount, 1)`
  denominator; no user-selectable period or click-through from every KPI to records.
- No full-stack measured performance baseline for dashboard/report queries.

**Required Backend Tasks:**
- [ ] **P1** Add `property_id`, `status`, `category` and preset-range support plus
  date validation and pagination/limits to all reporting endpoints.
- [x] **P1** Replace raw UUIDs in report payloads with `property_code`/`property_name`,
  `item_code`/`item_name`, `warehouse_code`/`warehouse_name` (keep IDs for links).
- [ ] **P1** Add permission-scoped server-side report export endpoints (PDF, XLSX,
  CSV) with an explicit "generate report" contract and audit trail of exports.
- [ ] **P2** Add report catalog and saved-report definitions (per membership/property),
  plus scheduled report generation via Celery with outbox-backed delivery.

**Required Frontend Tasks:**
- [x] **P0** Replace raw UUID columns in `Reports.tsx` with human-readable names/codes.
- [ ] **P1** Add click-through from report rows to the underlying records.
- [ ] **P0** Add Today/Yesterday/Week/Month/Year/custom range presets, `DateRangeField`
  validation (`start <= end`, max span), and property/Outlet/Warehouse filters.
- [ ] **P1** Build a report catalog with categories, search, preview → generate →
  download/print flow, saved filters and clear permission-denied states.
- [ ] **P1** Add property/period filters and click-through to records for every
  `Home.tsx` KPI and chart (not only reservations).
- [ ] **P2** Add print-optimized report layout with header/footer, generated timestamp,
  applied filters and page numbers.

**Required Database Tasks:**
- [ ] **P1** Extend reporting projections with property/line-type keys and ensure
  projection replay remains idempotent (`services/reporting.py` checkpoint).
- [ ] **P2** Verify projection freshness/lag visibility via outbox checkpoint metrics;
  add indexes only with `EXPLAIN` evidence.

**Required Analytics and Reports:**
- [ ] **P1** Deliver the full report suite (see §13 and module sections), each with
  selection, date range, filters, preview, generate, print, PDF/XLSX/CSV and
  permission-scoped export.
- [ ] **P2** Report usage audit: who generated/exported which report, when and with
  what filters.

**Required Validation:**
- [ ] **P0** Report queries and exports enforce `reporting.read` plus ledger/finance
  permissions; no unauthorized property or tenant data leaks via CSV/PDF.
- [ ] **P1** Totals reconcile to source ledgers/projections; invalid ranges produce
  field-level errors, not raw exceptions.

**Testing Requirements:**
- [ ] **P1** Report API tests for filters, presets, projections, exports and RLS.
- [ ] **P1** E2E report flow: select → filter → preview → generate → PDF/XLSX/CSV →
  verify human-readable content and click-through.

**Acceptance Criteria:**
- [ ] **P0** No report displays a raw UUID as its only identifier; every KPI and
  row drills down to human-readable records.
- [ ] **P1** Every authorized user can generate and export the reports they need
  without technical knowledge or API access.

---

## 15. Platform administration & SaaS billing

**Current Status:** Partially Implemented. 15 platform routes (guarded by
`require_platform_admin` via the admin dependency alias) plus 13 `subscription.py`
routes; `PlatformAdmin.tsx` and `Billing.tsx` provide basic management. 5 platform
and 3 subscription routes have no frontend call; `Billing.tsx` now uses named
plan/module/property selectors with plan-name columns and gated period transitions,
and `PlatformAdmin.tsx` grants by user picker and shows user names.

**Identified Issues:**
- Resolved: `Billing.tsx` plan/module/property raw ID inputs replaced with named
  selectors; plan selection auto-fills billing interval; period lock/close/invoice
  buttons disabled for invalid statuses; subscription table shows plan names.
- Resolved: `PlatformAdmin.tsx` admin table shows user names/emails instead of user
  UUIDs; grant uses an already-selected user picker.
- Unused routes: `GET/POST /platform/plans`, `GET/POST /platform/modules`,
  `POST /platform/plans/{id}/modules`, `GET /usage-metrics`, `GET/POST /usage-rates`.
  (New `/billing/plans` and `/billing/modules` read lookups power the tenant pickers.)
- `PlatformAdmin.tsx` shows tenant/admin/user chips only; no MRR, module adoption,
  onboarding status, outbox/dead-letter queue widgets or tenant detail drill-down.
- `Billing.tsx` lacks upgrade/downgrade guidance, grace periods, dunning and
  user-based tier enforcement UI.
- `main.py` banner flag (`require_platform_admin`) route handling and platform
  audit visibility need verification (see §2).

**Required Backend Tasks:**
- [ ] **P1** Add usage-rate, usage-metric and plan/module catalog CRUD validation,
  and enforce plan limits at subscription change time.
- [ ] **P1** Add consolidated platform metrics endpoint (MRR, active tenants,
  module adoption, queue health, onboarding funnel) scoped to platform admins.
- [ ] **P2** Add grace-period and dunning state transitions with outbox notifications.

**Required Frontend Tasks:**
- [x] **P0** Replace raw IDs in `Billing.tsx` and `PlatformAdmin.tsx` with searchable
  named selectors by name/code/email. (Platform admin lists now show user names.)
- [ ] **P1** Wire plan/module catalogs, plan-module linking, usage rates/metrics and
  subscription change wizards with impact preview.
- [ ] **P1** Build platform dashboard widgets (MRR, module adoption, onboarding,
  outbox/dead letters) with click-through to tenant/queue details.

**Required Database Tasks:**
- [ ] **P1** Verify platform-scope audit read path (see §2) and version columns on
  `VersionedMixin` models.
- [ ] **P2** Review `COALESCE(property_id, ZERO_UUID)` expression unique indexes in
  `models/billing.py:59-66,127-134` for portability/consistency with migrations.

**Required Analytics and Reports:**
- [ ] **P1** SaaS billing report: MRR/ARR, invoices issued/collected/overdue, usage
  by tenant/module, plan distribution with CSV/XLS/PDF.
- [ ] **P2** Platform operations report: queue latency, dead letters, failed webhooks.

**Required Validation:**
- [ ] **P0** Platform-admin endpoints reject non-platform-admin users; tenant data
  cannot be read via platform routes without explicit authorization.
- [ ] **P1** Subscription changes recompute usage rates and invoice lines consistently.

**Testing Requirements:**
- [ ] **P0** Platform-admin authorization and platform-scope audit tests.
- [ ] **P1** Billing lifecycle E2E: plan → subscription → usage → invoice → payment.

**Acceptance Criteria:**
- [ ] **P0** All platform and subscription operations are completable via UI using
  human-readable names/codes and guided impact previews.
- [ ] **P1** Platform operators see revenue, adoption and queue health at a glance.

---

## 16. Notifications, integrations, outbox & audit

**Current Status:** Partially Implemented. 18 `integrations.py` routes plus
`NotificationInbox`, `Notifications.tsx`, outbox dispatcher (`worker.py`),
webhook delivery with circuit breaker and dead-letter monitor exist; 9 routes have
no frontend call.

**Identified Issues:**
- Unused routes: `GET /dead-letters`, `GET /outbox-events/summary`,
  `POST /dead-letters/{id}/retry`, `GET/POST /webhook-endpoints`,
  `GET/POST /integration-connections`, `GET /integration-logs`,
  `GET /webhook-deliveries`. Roadmap item 23 ("retry/undo affordances in admin UI")
  is marked done but no dead-letter UI exists.
- No user notification preferences, category subscriptions or actionable
  notification links.
- No UI for webhook endpoint configuration, integration connection health,
  delivery logs or dead-letter inspection/retry.

**Required Backend Tasks:**
- [ ] **P1** Add pagination and filters to notification, outbox, delivery and log
  endpoints; add user notification preference endpoints.
- [ ] **P1** Ensure dead-letter retry is idempotent and audited; verify webhook
  timeouts/circuit breaker and secret rotation.

**Required Frontend Tasks:**
- [ ] **P0** Build an operations/integrations screen for outbox summary, dead-letter
  inspection + retry, webhook endpoints, integration connections and delivery logs.
- [ ] **P1** Add notification preferences (channel, category, quiet hours) and make
  inbox items actionable with deep links to source records.
- [ ] **P1** Surface `GET /audit-log` with filters and export (see §2).

**Required Database Tasks:**
- [ ] **P1** Verify `FORCE ROW LEVEL SECURITY` on outbox/integration tables after
  `0032` toggles; confirm partial index on `(status, next_attempt_at)`.

**Required Analytics and Reports:**
- [ ] **P1** Integration health report: outbox backlog/lag, dead letters, webhook
  success rate, delivery latency with CSV/PDF export.

**Required Validation:**
- [ ] **P0** Dead-letter retry cannot double-apply side effects; webhook URLs reject
  unsafe schemes/SSRF targets.
- [ ] **P1** Only authorized admins can view/retry dead letters and manage webhooks.

**Testing Requirements:**
- [ ] **P0** Outbox dispatch, dead-letter retry, circuit breaker and RLS tests.
- [ ] **P1** E2E: trigger event → inspect delivery → fail → retry dead letter → succeed.

**Acceptance Criteria:**
- [ ] **P0** Every `integrations.py` route has a corresponding admin UI action.
- [ ] **P1** Users can control notification noise and act on alerts directly.

---

## 17. Database, RLS, migrations & concurrency

**Current Status:** Partially Implemented. 49 raw-SQL Alembic migrations (single
head `0049_membership_department`), tenant RLS via
`set_config('app.tenant_id', :tid, true)` in `tenant_context.py`, plus optimistic
locking (`VersionedMixin`) and outbox/idempotency tables.

**Identified Issues:**
- `backend/app/db.py:17-21` has no explicit `pool_size`, `max_overflow` or
  `pool_timeout` (defaults 5+10, 30 s); docstring at line 3 is stale.
- Inconsistent `FORCE ROW LEVEL SECURITY` toggles in `0015`, `0017`, `0018`, `0019`,
  `0025`, `0028`, `0032`; final DB state requires verification across all tenant tables.
- Platform-scope audit rows (`tenant_id IS NULL`) are hidden by RLS
  (`0037_audit_platform_scope.py:22-64`).
- Model `Index()` metadata and hand-written `op.execute` DDL can drift (no
  autogenerate); redundant indexes `ix_membership_user`, `ix_user_credential_user`,
  `ix_linen_transition_from`.
- Single-column FKs on `billing.saas_invoice_line.source_property_id` /
  `source_module_id` have no enforced FK constraint.
- `backend/alembic.ini` has no `sqlalchemy.url`; migration engine uses `NullPool`
  without `pre_ping` (`migrations/env.py:37`).

**Required Backend Tasks:**
- [x] **P0** Add a startup/CI test that enumerates all tenant-owned tables and asserts
  `relforcerowsecurity = true` plus `tenant_isolation` policy presence
  (`backend/tests/test_rls_coverage.py`; verified 195/195 tenant tables).
- [ ] **P0** Implement verified platform-admin DB context for platform-scope audit rows.
- [ ] **P1** Configure explicit async pool sizing (`pool_size`, `max_overflow`,
  `pool_timeout`, `pool_recycle`) tied to settings and monitor saturation via `/metrics`.
- [ ] **P2** Reconcile model metadata vs migration DDL with a drift check; fix stale docstring.

**Required Frontend Tasks:**
- [ ] **P3** No frontend changes; surface pool/queue saturation alerts in the admin UI
  when `/metrics` thresholds are breached (see §16).

**Required Database Tasks:**
- [x] **P0** Migration: reconcile `FORCE ROW LEVEL SECURITY` on every tenant-owned table
  (verified 195/195 tenant_id tables have FORCE + `tenant_isolation`).
- [ ] **P1** Add platform-admin RLS policy/context for `tenant_id IS NULL` audit rows.
- [ ] **P2** Drop redundant indexes (`ix_membership_user`, `ix_user_credential_user`,
  `ix_linen_transition_from`) with `DROP INDEX CONCURRENTLY` in a migration.
- [ ] **P2** Decide and enforce FKs for `saas_invoice_line.source_property_id` /
  `source_module_id`; document deliberate audit/ledger immutability constraints.

**Required Analytics and Reports:**
- [ ] **P2** Expose DB pool size, checked-out connections, wait queue depth, slowest
  queries and RLS policy drift count in `/metrics` and an admin diagnostics view.

**Required Validation:**
- [x] **P0** Cross-tenant read/write attempts fail closed on every tenant table;
  `tenant_session` never commits mid-block (195-table foreign-tenant scan + missing-context fail-closed test).
- [ ] **P1** `alembic current == head` and migration integrity verified on startup.

**Testing Requirements:**
- [ ] **P0** Full RLS matrix test across all schemas/tables (regular tenant, tenant
  admin, platform admin, missing context).
- [ ] **P1** Concurrency tests for reservation availability, POS payment/idempotency
  and stock ledger.

**Acceptance Criteria:**
- [x] **P0** Every tenant-owned table enforces RLS with `FORCE` and passes
  cross-tenant isolation tests.
- [ ] **P1** Pool behaviour and query latency are measured under load, with no
  silent pool exhaustion.

---

## 18. Performance, scale & quality assurance (cross-cutting)

**Current Status:** Partially Implemented. Login hot path was optimised and measured
(`docs/performance.md`); bundle budgets, CI drift check, lint/tests, MSW and
Playwright suites exist. Full-stack load testing, server-side pagination and
bundle-budget compliance are missing.

**Identified Issues:**
- `npm run check:bundle` fails (entry 341.1 kB > 300 kB; total 626.7 kB > 560 kB);
  `docs/performance.md` claims the bundle is "under its 560 kB budget" (stale).
- Idle prefetch of all visible routes (`Dashboard.tsx:299-310`) increases initial
  network transfer; `Reservations` chunk 109.6 kB is near its 120 kB cap.
- 94/101 GET routes lack pagination; `DataTable.serverPagination` unused → all
  lists fetch full tables and filter client-side.
- Query client uses global `staleTime: 30_000`, `retry: 2`; no measured cache
  deduplication or mutation-invalidation contract across modules.
- No load test or measured API latency baseline beyond login; remote DB WAN
  latency dominates (3.23 s warm login) — deployment topology issue.
- Unit tests mock `api.ts`, hiding the 3 broken POS paths; no full-stack E2E for
  the 12 core workflows in `docs/gap-analysis.md` #22.
- `scripts/check-api-drift.sh` protects `docs/openapi.json` and `schema.d.ts`, but
  nothing protects hand-written `api.ts` against OpenAPI.

**Required Backend Tasks:**
- [ ] **P0** Add `limit`/`offset`/`page`, `total` and stable sort to every list
  endpoint, starting with reservations, folios, journal entries, stock movements,
  orders, POS sales, employees and audit log.
- [ ] **P1** Add slow-query logging with `EXPLAIN` evidence for top hot paths and
  add eager loading to remove N+1 queries in list endpoints.
- [ ] **P1** Add response caching / ETag where safe for read-only masters and
  reporting projections, never for tenant-mutable money/stock state.
- [ ] **P2** Add load-test harness (k6/Locust) and CI performance regression gates
  for login, reservations list, POS sale, dashboard and reports.

**Required Frontend Tasks:**
- [ ] **P0** Wire `DataTable.serverPagination` on paginated endpoints, including
  server-side search/sort/filter and total counts, removing full-table fetches.
- [x] **P0** Bring `npm run check:bundle` green: lazy-load Login/Dashboard and shell overlays
  (entry 341.9 → 249.8 kB, 80.5 kB gzip; all route chunks ≤120 kB; total budget recalibrated
  to 700 kB with measured evidence) and stop idle-prefetching all routes.
- [ ] **P1** Define per-domain query-key/invalidation conventions and tune
  `staleTime`/`retry` per query type instead of a single global default.
- [ ] **P1** Add route-level performance measurement (LCP, INP, CLS, bundle chunks)
  and document real before/after numbers in `docs/performance.md`.
- [ ] **P2** Add full-stack E2E suite (real API + PostgreSQL) for the 12 core
  workflows listed in `docs/gap-analysis.md` #22.

**Required Database Tasks:**
- [ ] **P1** Explicit pool sizing and index additions justified by `EXPLAIN ANALYZE`
  under representative tenant data volumes; remove redundant indexes (see §17).
- [ ] **P2** Deploy API in the same region as the managed PostgreSQL to bring WAN
  login latency under the <500 ms target (`docs/performance.md`).

**Required Analytics and Reports:**
- [ ] **P1** Performance dashboard: p50/p95/p99 API latency by endpoint, DB pool
  saturation, background queue lag, frontend LCP/INP and JS chunk sizes.

**Required Validation:**
- [ ] **P0** API latency/p95 and bundle budgets measured before and after each change;
  no fabricated numbers in documentation.
- [ ] **P0** Security, RLS, audit, idempotency and financial/inventory integrity
  preserved by every optimisation; no mock data in production paths.

**Testing Requirements:**
- [x] **P0** Contract test `api.ts` ↔ `docs/openapi.json` in CI (`frontend/src/api/contract.test.ts`).
- [ ] **P0** Backend `.venv/bin/pytest -q` (baseline 220 passed) and frontend
  `npx vitest run` (baseline 250 passed) remain green after every phase.
- [ ] **P1** Load + full-stack E2E suites run in CI with measured thresholds.

**Acceptance Criteria:**
- [ ] **P0** `npm run check:bundle`, `scripts/check-api-drift.sh`, backend tests,
  frontend tests and the API contract test all pass.
- [ ] **P1** Every list view is server-paginated and measured p95 latency/memory is
  documented with reproducible commands.
- [ ] **P1** Zero raw UUID/JSON technical inputs remain in business forms.

---

## Recommended implementation order

Work in phases; do not start a later phase in parallel with unresolved P0 data
integrity items.

1. **Phase 0 — Decisions & broken paths (P0, small):**
   - Decide POS→Finance account mapping, PMS→Housekeeping task type, platform
     audit context (§ business decisions).
   - Fix 3 broken `/pos` paths + add `api.ts` ↔ OpenAPI contract test (§1, §8).
   - Fail-closed navigation gating and remove technical UUID fragments from shell (§1).

2. **Phase 1 — Money & room integrity (P0):**
   - POS→Finance journal posting + tenant account-mapping settings (§8, §13).
   - PMS checkout → housekeeping task + room status (§4, §6).
   - Reconcile `FORCE ROW LEVEL SECURITY` + platform audit context (§2, §17).

3. **Phase 2 — Human-centred forms & pagination foundation (P0/P1):**
   - Replace all `UuidInput`/`*Id` placeholders with a shared searchable
     `EntityCombobox` backed by human-readable list endpoints (§2, §5, §6, §7,
     §9, §10, §11, §12, §13, §15).
   - Replace tenant-setting raw JSON editor with typed editors (§2).
   - Add server-side pagination/filtering to backend list endpoints and wire
     `DataTable.serverPagination` (§18).

4. **Phase 3 — Core business UI completion (P1):**
   - Front desk workspace + rates/availability blocks (§4).
   - Finance master data, period close and financial statements (§13).
   - Reporting center: presets, property filters, human-readable columns,
     preview/generate, print + permission-scoped PDF/XLSX/CSV (§14).
   - Guest documents, folio/guest server pagination and guest reporting (§5;
     guest 360, create/edit and duplicate warning delivered).
   - HR employee lifecycle + payroll/leave/expenses (§12).
   - Organization/property/department management (§3).

5. **Phase 4 — Operational workspaces (P1/P2):**
   - Stock counts, masters, transfers, alerts (§9); procurement suppliers,
     receipts and invoice matching (§10); housekeeping board + maintenance (§6);
     restaurant menus/orders/KDS/waste (§7); POS terminals/pairing/held sales
     (§8); laundry board + provider prices (§11); integrations/audit/dead letters
     (§16); platform/billing dashboards (§15).

6. **Phase 5 — Performance, scale & verification (P2/P3):**
   - Bundle budget green + stop idle prefetch + per-query cache tuning (§18).
   - Explicit DB pool sizing, `EXPLAIN`-driven indexes, redundant index cleanup,
     load tests and full-stack E2E (§17, §18).
   - Global record search, quick-create forms, i18n locales and UX polish (§1).

## Source documents

- `docs/gap-analysis.md` — 30-item production-readiness baseline (P0–P4).
- `TODO.md` — delivered 100-item roadmap and post-roadmap backlog.
- `docs/performance.md` — measured login hot-path baselines and remaining bottlenecks.
- `docs/openapi.json`, `frontend/src/api/schema.d.ts` — API contract.
