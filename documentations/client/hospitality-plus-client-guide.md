---
title: "Hospitality Plus | Client Product Guide"
subtitle: "A practical guide to the product, people and operational workflows"
date: "24 December 2026"
---

<section class="cover">
  <img class="product-mark" src="media/hospitality-plus-logo.png" alt="Hospitality Plus logo" width="120" />
  <p class="cover-kicker">CLIENT PRODUCT GUIDE · 24 DECEMBER 2026</p>
  <h1>One connected<br />hospitality operation.</h1>
  <p class="cover-copy">A clear introduction to Hospitality Plus: what it brings together, how each team uses it, and where the current product boundaries are.</p>
  <div class="cover-rule"></div>
  <p class="cover-byline">Prepared by <strong>BEYOND Software Creation</strong></p>
  <p class="cover-note">A client-facing overview of the current software implementation. Screens, access, integrations and operating procedures depend on the configured deployment.</p>
</section>

<div class="page-break"></div>

## Welcome

Hospitality Plus is a multi-property hospitality management workspace designed to connect the guest journey with the work behind it. Reservation, front-desk, guest folio, food service, point of sale, housekeeping, inventory, procurement, finance, payroll, notifications and reporting capabilities sit within one role-aware application.

This guide is written for hotel owners, department leads, operational staff and implementation partners. It uses fictional examples and diagrams to show how work can move across teams. It is a product guide, not a deployment contract: confirm enabled modules, integrations, policies, data migration and service commitments for each client environment.

An accompanying [visual client overview](hospitality-plus-overview.html) introduces the product and its operating model.

<div class="callout">
  <strong>In one sentence</strong>
  <p>Hospitality Plus helps teams follow work from a reservation or operational request through service, settlement and management review, while keeping access scoped to the user's tenant, permissions and selected property.</p>
</div>

## Contents

1. [Product at a glance](#product-at-a-glance)
2. [What teams can do](#what-teams-can-do)
3. [Roles and start-to-finish journeys](#roles-and-start-to-finish-journeys)
4. [Operational workflows](#operational-workflows)
5. [Examples and sample outputs](#examples-and-sample-outputs)
6. [Controls, security and accessibility](#controls-security-and-accessibility)
7. [Current scope and items to confirm](#current-scope-and-items-to-confirm)
8. [Implementation and handover](#implementation-and-handover)
9. [About the creator](#about-the-creator)

## Product at a glance

### A connected set of workspaces

| Workspace | What it helps the team do |
|---|---|
| Home and front desk | Review the day, arrivals, in-house stays, departures and occupancy signals; move into reservations and guest work. |
| Reservations and guests | Create and update reservations, quote rates, maintain guest profiles, track reservation status and view reservation history. |
| Folios | Review guest charges, deposits, payments and balances; post a payment and print a folio. |
| Housekeeping and operations | Create, assign and complete room tasks; record inspections; look up room status; raise maintenance requests and work orders. |
| Restaurant and kitchen | Create restaurant orders, submit them to kitchen tickets and move preparation lines through service states. |
| POS | Open and close cashier shifts, sell items, take split payments, hold and resume sales, issue receipts, and run controlled refund workflows. |
| Inventory and procurement | Review stock balances and movements; create purchase requests, submit and approve requests, and turn approved demand into supplier orders. |
| Laundry | Record laundry jobs and linen lines, dispatch work, receive items and capture condition. |
| Finance and payroll | Work with accounting books and periods, draft and post balanced journals, manage accounts payable invoices and payments, and process payroll runs through calculation, approval and posting. |
| Reports and notifications | Review occupancy, revenue and stock views over a chosen date range; manage available notification templates and read in-app notifications. |
| Access and platform administration | Manage tenant memberships and roles, administer platform tenants and subscription/billing records, and view permission assignments. |

The application navigation currently groups its 21 entries into seven work areas. The chart counts navigation entries, not feature depth or user activity.

![Number of navigable workspaces by application area](media/workspace-map.png)

### How the parts fit together

The browser application calls a protected API. Authentication identifies a user and tenant; permission checks decide which workspaces and actions are available. Business services validate changes, record auditable events where configured, and store tenant-scoped data. Background processing supports selected asynchronous work. Reports read operational data through reporting endpoints.

![High-level product architecture](media/product-architecture.png)

**Illustrative architecture:** a logical view of the current product, not a deployment topology or client-specific integration diagram.

## What teams can do

### Guest and property operations

- Create tentative or confirmed reservations using property, guest, accommodation category, dates and quoted amount.
- Review, confirm, cancel or mark reservations as no-show; check a guest in or out, change a room assignment and inspect reservation history.
- Open a guest folio from check-in, review posted lines and balance, record deposits or payments, and retain reversals/refunds as visible records.
- Use a daily home board to distinguish arrivals, current in-house stays and departures; act on eligible arrival/departure transitions.
- Create housekeeping tasks, assign them to an employee, move them through task states, record an inspection and complete the work.
- Record a maintenance request and progress a work order with costed lines through completion.

### Website booking requests (direct website)

- Connect a property website to Hospitality Plus (for example, Villa 123 website) with a secure booking connection and API key.
- Choose the booking mode per property: **Request to book** (staff approves), **Instant confirmation** (auto-confirm when available/rules pass), or **Deposit-based confirmation**.
- Receive website reservation requests into **Reservations → Website requests** with guest details, stay dates, pricing snapshot, status and activity history.
- Review requests, mark under review, approve/confirm, decline, request/record deposit, or cancel with notes and audit trail.
- Confirmed website requests create/link to normal PMS reservations so front desk, housekeeping, folio and reporting use the same source of truth.

### Food service, cashiering and stock

- Create restaurant orders and submit them to the kitchen workflow; kitchen staff can work tickets and mark lines ready.
- Open a POS shift with a float, sell by item search or barcode entry, apply supported service charges/tips, hold a sale, and use more than one payment tender.
- Charge an eligible sale to a guest folio; issue and reprint receipts from sales history.
- Request a refund against an original sale; a different authorized manager approves or rejects the request.
- Reconcile expected cash against counted cash at shift close; retain shift variances and print the Z report.
- Review warehouse balances and movement history, and post supported stock movements with quantity and cost.
- Route purchase requests through submission, approval and supplier-order creation.

### Finance, people and oversight

- Prepare balanced journal entries within an open accounting period and post them through the permitted workflow.
- Record supplier invoices, track balances and record finance payments.
- Create payroll runs for a legal entity and period, calculate, approve and post a run against a selected journal.
- Review occupancy, revenue and stock reports with a date-range filter.
- Use tenant-aware memberships, role permissions, property selection, notifications, billing and platform administration.

## Roles and start-to-finish journeys

Access is configured for each tenant. The examples below describe typical responsibilities; they are not fixed built-in job descriptions. A deployment administrator should map actual staff roles to the least privilege needed for their work.

### 1. Owner or tenant administrator — prepare a property for daily use

1. **Establish the workspace:** provision the tenant and the organization/property structure for the client environment.
2. **Set up operational reference data:** configure accommodation categories and units, rates, departments, warehouses, suppliers, menu items, employees and accounting books/periods as required by the selected modules.
3. **Invite the team:** create or invite memberships, assign role templates or tenant roles, and grant only the relevant permission codes.
4. **Check access:** sign in under representative staff roles and verify that the correct modules and properties are visible.
5. **Go live with a controlled opening:** load or create opening reservations and stock according to the agreed migration and reconciliation plan.
6. **Review activity:** use reports, audit information and operational lists to supervise work and resolve exceptions.

**Outcome:** staff enter a prepared, permission-scoped workspace rather than a shared administrator account.

### 2. Reservations agent or front-desk colleague — reservation through settlement

1. Search the reservation list or start a new reservation.
2. Select the property, guest, accommodation category, dates and rate; review the quoted amount and save the reservation.
3. Confirm the booking when ready, then open the record to review status, guest and room assignment.
4. At arrival, verify the booking and complete check-in. The guest folio is available for stay charges.
5. During the stay, review folio lines and record authorized deposits or payments. Room-charge sales can be allocated to the folio when that workflow is configured.
6. At departure, check out the guest, review the folio balance, collect or reconcile payment and print the folio as needed.
7. Review the reservation history if a status or room change needs an audit trail.

![Reservation and guest stay journey](media/guest-journey.png)

**Typical handoff:** the front desk handles the guest/reservation record; housekeeping receives and completes room work; finance reviews settlement and accounting records.

### 2a. Property website / reservations team — website request through confirmation

1. An administrator opens **Integrations** and creates a Website Booking Connection for the property (select property, name the website, set allowed website origins, choose booking mode, and configure deposit/hold/currency rules).
2. Copy the generated API key once and provide it to the website developer (the key is shown only at creation/rotation).
3. The property website calls the public booking API to show availability/pricing and submit a reservation request (or instant-confirmed booking, depending on mode).
4. Staff open **Reservations → Website requests** to review new requests (guest, dates, room/category, total, deposit, status, notes).
5. For Request-to-book: mark under review, then approve/confirm or decline (with reason). For deposit flows: approve to request deposit, then mark deposit paid/verified before confirmation.
6. On confirmation, Hospitality Plus creates/links the normal PMS reservation and keeps request history/audit. Front desk, housekeeping and folio workflows continue from that reservation.
7. If dates are no longer available or a hold expired, the request is not auto-confirmed; staff reconcile payment/alternatives manually.

**Outcome:** direct website bookings enter the same Hospitality Plus inventory and reservation workflow, without manual re-entry or double-booking.

### 3. Housekeeping lead or room attendant — task through room readiness

1. Review the housekeeping task table or board for pending and assigned work.
2. Create a task against the property, room and task type if one does not already exist.
3. Assign the task to an employee; the attendant moves the work into progress.
4. Perform the task and record the required room inspection, including the inspection result/items when applicable.
5. Complete the task and verify the room status lookup reflects the current operational status.
6. If a fault is found, create a maintenance request; the responsible colleague can create a work order, add work/cost lines and complete the order.
7. Notify the front desk through the agreed operating practice when the room is ready for assignment.

**Outcome:** cleaning and maintenance work are represented as trackable records rather than unstructured handover notes.

### 4. Restaurant and kitchen team — order through fulfilment

1. Restaurant staff choose an outlet and create an order with menu lines.
2. Submit the order to the kitchen workflow; the kitchen sees open tickets and preparation lines.
3. Kitchen staff update line readiness; restaurant staff fulfil the order.
4. Record the payment through the configured restaurant/POS path. If the order is a guest room charge, select the guest folio and validate the final posting.
5. Cancel or correct work using the permitted status/action flow; do not silently overwrite completed financial records.

**Outcome:** service staff and kitchen staff work from the same order record, with a clear handoff from order entry to preparation.

### 5. Cashier — opening float through reconciled shift

1. Sign in to the permitted cashier workspace and select the configured terminal.
2. Open a shift by entering the opening float. Only one shift can be open on a terminal at a time.
3. Scan or search for products, adjust quantities, and apply permitted tip/service-charge options.
4. Add one or more payment tenders; charge is enabled only when the amount due is covered. A sale may be held and resumed while the shift is open.
5. Provide a receipt; use sales history to reprint when required. Refund requests reference the original sale and require a different authorized approver.
6. At closing, stop selling, count the cash, compare counted with expected, close the shift and print the Z report.
7. Resolve variance using the shift/payment/refund details and agreed cash handover controls.

**If offline:** supported POS sales can queue locally and replay with stable client keys after reconnection. Do not clear browser storage while transactions remain queued; sync and confirm the queue is empty.

### 6. Storekeeper and buyer — stock need through supplier order

1. Review the stock balance and movement history for the relevant warehouse.
2. Record or investigate a stock need and prepare a purchase request with item/description, quantity, unit and estimated unit cost.
3. Submit the request to an authorized approver; the approver approves or rejects it.
4. Convert an approved request into an order by selecting a supplier and legal entity; issue the order when authorized.
5. Record the physical receipt and stock movement using the agreed receiving controls.
6. Pass the supplier invoice to finance to check against the ordered and received goods, then record the payable/payment workflow.
7. Review the updated balance and movement record.

![Procure-to-pay workflow and control points](media/procure-to-pay.png)

### 7. Accountant or finance lead — invoices, journals and period close

1. Confirm that the correct legal entity, accounting book and financial period are selected and open.
2. Enter supplier invoices and verify invoice number, supplier, date and amount against source documents.
3. Prepare a journal entry with equal debit and credit totals; keep it in draft until reviewed.
4. Post the journal under the user's permission and the tenant's approval policy.
5. Record finance payments against the applicable invoice and validate remaining balances.
6. At period close, review postings and operational reports, resolve differences with source teams, and close the period according to the client's accounting policy.

**Important:** POS revenue/tax/cash automatic posting into the general ledger requires tenant-specific account mapping. Do not assume POS sales are already auto-journaled; use the agreed accounting interface/reconciliation procedure until that mapping is implemented and verified.

### 8. HR or payroll administrator — payroll run through posting

1. Confirm the legal entity, accounting book and open financial period for the run.
2. Create a payroll run with the approved payroll period dates.
3. Calculate the run and review the net total/status against the organization's approved payroll inputs.
4. Obtain approval from the authorized reviewer.
5. Post the approved run against the relevant journal entry; retain the posted run and journal references for reconciliation.
6. Protect payroll information using tenant roles and the organization's employee-data handling policy.

The broader HR data model includes employee, contract, leave and attendance concepts; verify which of those workflows are exposed in the selected client's interface before training or contracting them as available.

### 9. Platform administrator — tenant lifecycle and subscription oversight

1. Provision a tenant and initial administrator through the configured platform onboarding process.
2. Assign the intended plan/modules and set up the tenant's properties and primary administrator.
3. Monitor tenant status, module/subscription records and billing-period records.
4. Support onboarding and access issues without using a tenant user's credentials.
5. Escalate platform-level exceptions with the request identifier and operational logs, following the deployment's support process.

Platform administration is a distinct global scope; it is not a hotel employee role and should be limited to authorized platform operators.

## Operational workflows

### Daily operating rhythm

| When | Team | Suggested review |
|---|---|---|
| Opening | Front desk | Arrivals, expected departures, in-house guests, room assignment and unsettled folios. |
| Opening | Housekeeping | Pending tasks, assigned workload, inspections and out-of-service/maintenance notes. |
| Each service | Restaurant / kitchen | Submitted orders, open kitchen lines, service status and charge/payment destination. |
| Each shift | Cashier / supervisor | Terminal, float, held sales, refund approvals and cash movements. |
| Receiving | Store / buyer | Purchase approvals, goods received, stock movements and supplier documents. |
| Closing | Finance | Posted journals, open invoices, payments and period status. |
| End of day | Manager | Occupancy/revenue/stock views, exceptions and handovers. |

### Weekly and month-end rhythm

1. Review stock movements and physical counts under the property’s count/adjustment policy.
2. Clear held/refund and purchase approval queues; resolve old housekeeping or maintenance tasks.
3. Review occupancy, revenue and stock reports for the chosen period and property context.
4. Reconcile POS shifts and guest folios with source receipts and payments.
5. Confirm supplier invoices and payment allocations; draft and post approved journals.
6. Calculate, review, approve and post payroll according to the organization's payroll calendar.
7. Confirm all financial activity belongs to the intended open period before close.
8. Preserve exports/backup evidence using the deployment's data-retention and backup procedures.

These are operating recommendations; the client's accounting, tax, labour, safety and cash-control policies remain authoritative.

## Examples and sample outputs

### Worked folio example

The following figures are fictional and demonstrate arithmetic only; they are not live property data, a rate quote, a tax calculation or a payment instruction.

| Sample folio activity | Amount (LKR) |
|---|---:|
| Room charge: 2 nights × LKR 40,000 | 80,000 |
| Restaurant charge posted to folio | 12,500 |
| Total charges | 92,500 |
| Payment recorded | (50,000) |
| Illustrative remaining balance | 42,500 |

![Illustrative folio charges, payments and remaining balance](media/sample-folio-chart.png)

**Suggested review:** match the room charges to the reservation, confirm that the restaurant charge belongs to the correct folio, identify the payment reference, and reconcile the remaining balance before checkout.

### Purchase request example

| Field | Fictional example |
|---|---|
| Request | PR-1042 |
| Need | 50 replacement bath towels |
| Origin | Housekeeping |
| Control | Supervisor review → authorized approval |
| Next step | Convert approved request to supplier order |
| Receipt | Verify delivered quantity and record stock movement |
| Invoice | Finance checks supplier document before payment |

IDs and values in examples are placeholders. Use the real client tenant's numbering and approval rules after configuration.

### Handover example

> **Front desk → housekeeping:** Room 204 checked out; create or confirm the turnover task.  
> **Housekeeping → front desk:** Room 204 inspected and ready; update the agreed room-status handoff.  
> **Front desk → finance:** Folio settled; retain the printed/exported folio and payment reference.  
> **Cashier → supervisor:** Shift closed; compare expected and counted cash and investigate any variance.

## Controls, security and accessibility

### Access and tenant boundaries

- A tenant code is part of sign-in; users need an active membership in that tenant.
- Workspaces and actions are filtered by permission. Roles/memberships are managed separately from platform administrators.
- Tenant-owned data is isolated at the database boundary; the interface is not the security boundary.
- Sensitive actions such as POS refunds require a separate authorized approver; the requester cannot approve their own refund.
- Login attempts and important denials are audited; access and role changes can invalidate sessions.

### Money and record integrity

- Journal entry drafts must balance debit and credit before submission/posting.
- Open-period and status checks constrain financial actions.
- Idempotency keys protect supported money/stock submissions against accidental duplicate retries.
- Reversals remain visible for traceability instead of rewriting the original folio line.
- POS shifts keep an expected-versus-counted cash comparison and a recorded variance.

### User experience and accessibility

- Responsive layout supports desktop, tablet and phone-sized screens, including a mobile navigation drawer and bottom shortcuts.
- Lists can provide search, sorting, pagination, saved table preferences and responsive card layouts depending on the module.
- Forms provide labels, validation feedback, submission states and explicit errors.
- Keyboard focus, skip links, live announcements, screen-reader labels and reduced-motion preferences are built into shared UI patterns.
- A dark theme is available where enabled by the user.

### Security posture and deployment responsibility

The implementation documents JWT-based authentication, refresh-token rotation, server-side permission checks, tenant-scoped data access, security headers, request limits, rate limits on public authentication paths, structured request IDs, and audit controls.

These are engineering controls, not a third-party certification or a substitute for a client security review. The operator must configure secrets, TLS/reverse proxy, database/Redis, backup and restore, monitoring, retention, user lifecycle, incident response and any privacy/legal notices for the deployment. Never share passwords or access tokens in a client handover.

## Current scope and items to confirm

The codebase contains a broad working foundation, but some capabilities have known boundaries. These points are included to keep implementation and client expectations aligned:

| Area to confirm | Current boundary to plan around |
|---|---|
| POS and general ledger | POS sales/shift/refund flows are present; automatic POS-to-GL posting needs tenant-specific account mapping and reconciliation. |
| Financial reporting | Occupancy, revenue and stock reporting are present. Full P&L, balance-sheet, cash-flow, ageing and budget-vs-actual workspaces are not listed in the current UI scope. |
| Multi-property oversight | Property selection and property-level operations are available; consolidated group-wide financial reporting should be confirmed as a separate requirement. |
| Guest CRM | Guest records and folios exist; loyalty, marketing campaigns, duplicate detection and a full guest 360-degree profile are outside the confirmed current scope. |
| External channels and payments | Do not assume OTA/channel-manager connectivity, payment-gateway capture or card tokenization; confirm each provider and integration before promising it. |
| Direct website booking | Website booking connections, public availability/request APIs, website-request review/approval flow, and channel mapping/sync foundations are now implemented. Confirm per-property booking mode, deposit rules, allowed origins, rate source, and gateway (e.g. PayHere) before go-live. Real-time Agoda/Booking.com sync still requires certified provider/channel-manager adapters. |
| Approval orchestration | Module-level approvals exist in workflows such as refunds, purchase requests, leave/expenses or payroll; a unified delegated approval inbox is not part of the confirmed baseline. |
| HR depth | Payroll runs are exposed; employee/contract, leave-calendar, attendance-correction and payslip workflows should be verified for the selected client build. |
| Reporting automation | Date-filtered reports are available; scheduled reports, a report catalogue and direct PDF export should be treated as additional scope unless separately demonstrated. |
| Restaurant operations | Orders and kitchen tickets are available; table management, menu modifiers, order transfer/splitting and advanced floor planning need separate confirmation. |
| Scale and operations | Validate data volume, latency, concurrency, backup/restore objectives and support monitoring against the client's deployment and service targets. |

**Before sign-off:** run a client-specific demonstration using an agreed sample tenant, review each row above, identify integrations and ownership, and record any accepted limitations or extensions in the project statement of work.

## Implementation and handover

### Discovery checklist

- [ ] Number of tenants, organizations, legal entities and properties.
- [ ] Departments, accommodation types, units, rates, tax rules and business-day conventions.
- [ ] Guest/reservation migration source, data quality, deduplication and reconciliation owner.
- [ ] POS terminals, warehouses, menu/catalog, shift controls and refund authority.
- [ ] Inventory units, suppliers, approval limits and receiving controls.
- [ ] Chart of accounts, journals, financial periods, tax treatment and POS account mapping.
- [ ] Payroll calendar, legal entity, approval roles and protected-data access.
- [ ] Notifications, identity provider, webhooks, payment gateways and OTA/channel-manager needs.
- [ ] User roles, permission owners, mobile devices and staff training plan.
- [ ] Hosting, backup/restore target, observability, retention, support contact and incident process.

### Suggested implementation sequence

1. **Align scope:** map requirements and known boundaries; decide what is baseline, integration, customization or later phase.
2. **Configure the environment:** deploy API, database, worker, cache and frontend; set secrets, TLS, monitoring and backups.
3. **Set up tenant and controls:** create organization/property structures, periods, permissions, roles and named administrators.
4. **Load and reconcile reference data:** units, users, suppliers, menu, inventory, accounts and approved migration data.
5. **Verify workflows:** run role-by-role acceptance cases across reservation/check-in/check-out, housekeeping, restaurant/POS, purchasing and finance.
6. **Train and pilot:** test with representative users and non-production/sample data; capture feedback and sign-off.
7. **Launch with support:** monitor errors and queues, maintain backup evidence and review agreed measures with the client.

### Acceptance examples

- A permitted front-desk role can create, confirm and transition a reservation; an unpermitted role cannot perform restricted actions.
- A check-in creates/opens the intended folio and the checkout balance matches posted lines and payments.
- A housekeeping task can be assigned, inspected and completed; an incomplete task remains visible.
- A POS shift opens and closes; the Z report and recorded variance match the expected/count workflow.
- A refund cannot be approved by its requester.
- An approved purchase request can be converted to an order; received stock and its movement can be reconciled.
- A journal cannot be posted when debits and credits do not balance or the financial period is not open.
- A payroll run follows calculate → approve → post with the intended journal reference.
- Reports respect the selected date range and property context; sample figures reconcile to source data.
- Phone-width navigation and core forms remain usable without horizontal page overflow.

## About the creator

Hospitality Plus is presented by **BEYOND Software Creation**.

**T.D Rasindu Dulshan Siriwardhana**  
BSc Engineering (Computer Engineering)  
Email: [dulshansiriwardhanaofficial@gmail.com](mailto:dulshansiriwardhanaofficial@gmail.com)  
Phone: [+94 76 398 7108](tel:+94763987108)

BEYOND Software Creation — product concept, design and software engineering.

<div class="closing">
  <img class="closing-mark" src="media/hospitality-plus-logo.png" alt="Hospitality Plus logo" width="72" />
  <p class="closing-title">Better-connected hospitality operations.</p>
  <p>Hospitality Plus · Prepared by BEYOND Software Creation</p>
</div>

<div class="fine-print">Prepared 24 December 2026 · Illustrative examples use fictional data · Confirm features and integrations in the client deployment.</div>
