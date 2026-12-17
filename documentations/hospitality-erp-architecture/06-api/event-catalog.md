# Event Catalog

**Document ID:** API-02
**Status:** Blueprint catalog of domain events used by the diagrams and logical models. The full JSON schemas are written during implementation.

All events use the standard envelope from `03-database/schema-definitions/00-database-conventions.md`: `event_id`, `event_type`, `event_version`, `tenant_id`, `property_id` (where applicable), `occurred_at`, `aggregate_type`, `aggregate_id`, `correlation_id`, `payload`.

Consumers deduplicate on `event_id`. Failed events retry and then dead-letter (`integrations.outbox_dead_letter`).

---

## 1. Billable usage events (R-14)

A registered, billable `platform.usage_metric` turns one outbox event into exactly one `billing.usage_record`.

| Event type | Producer | Metric | Billable |
|---|---|---|---|
| `reservation.confirmed` | PMS | reservation confirmed | Yes |
| `restaurant.order.completed` | Restaurant and POS | completed order | Yes |
| `laundry.job.completed` | Laundry | completed laundry job | Yes |

Other events below are **not** billable. Cancellations and no-shows create no usage event.

---

## 2. Reservation and guest events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `reservation.checked_in` | PMS | Housekeeping, reporting | reservation id, unit, timestamp |
| `reservation.checked_out` | PMS | Housekeeping, Finance | reservation id, folio id |
| `reservation.cancelled` | PMS | Billing, reporting | reason, previous status |
| `reservation.no_show` | PMS | Billing, reporting | reservation id |
| `reservation.unit_changed` | PMS | Housekeeping | old unit, new unit |
| `folio.charge_posted` | Guests | Reporting | folio line id, source module |
| `folio.payment_recorded` | Guests | Finance | payment id, amount |
| `folio.closed` | Guests | Finance | folio id, finance reference |
| `deposit.received` | Guests | Finance | deposit id, amount |
| `deposit.applied` | Guests | Finance | deposit id, folio id |
| `refund.processed` | Guests | Finance | refund id, target, amount |

## 3. Restaurant events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `kitchen.ticket.ready` | Restaurant and POS | Notifications | order id, ticket id, station |
| `folio.charge_requested` | Restaurant and POS | Guests | order id, folio id, amount |
| `restaurant.waste_recorded` | Restaurant and POS | Inventory, reporting | item, quantity, reason |

## 4. Inventory and procurement events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `inventory.stock_issued` | Inventory | Reporting | movement id, item, quantity |
| `inventory.count_posted` | Inventory | Reporting | count id, variance summary |
| `goods_receipt.posted` | Procurement | Inventory, reporting | receipt id, movement ids |
| `purchase_request.approved` | Procurement | Reporting | request id |
| `supplier_invoice.matched` | Procurement | Finance | invoice id, AP reference |
| `supplier_payment.executed` | Procurement | Finance, reporting | request id, payment reference |

## 5. Finance events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `finance.journal_posted` | Finance | Reporting, audit | entry id, book, period |
| `finance.journal_reversed` | Finance | Reporting, audit | original and reversal ids |
| `asset.depreciation_posted` | Finance | Reporting | asset id, period, amount |

## 6. Laundry and operations events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `linen.condition_changed` | Laundry | Inventory, reporting | batch, from/to condition |
| `room.status.changed` | Housekeeping | PMS | unit, from/to status, correlation id |
| `work_order.completed` | Maintenance | Housekeeping, Finance, reporting | work order id, costs |

## 7. HR events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `employee.onboarded` | HR | Reporting | employee id, contract id |
| `leave.approved` | HR | Payroll | employee, leave type, days |
| `payroll.posted` | HR | Finance, Notifications | run id, journal reference |
| `expense.reimbursed` | HR | Finance, Notifications | claim id, payment reference |

## 8. Platform and SaaS events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `invitation.created` | Identity | Notifications | email, tenant, role |
| `subscription.changed` | Billing | Reporting | subscription id, change type |
| `saas_invoice.issued` | Billing | Notifications | invoice id, period, total |
| `saas_payment.allocated` | Billing | Reporting | payment id, invoice id, amount |

## 9. Integration events

| Event type | Producer | Consumers | Payload summary |
|---|---|---|---|
| `webhook.delivery_failed` | Integrations | Notifications | event id, endpoint, attempts |
| `outbox.dead_lettered` | Integrations | Notifications, platform audit | event id, reason |

---

## 10. Naming rules

1. `event_type` is `<aggregate>.<past_tense_action>` and is stable once published.
2. `event_version` increments only for a breaking payload change.
3. `aggregate_type` and `aggregate_id` identify the source row.
4. `correlation_id` links chains such as reservation → folio → finance interface.
5. Events never cross tenant boundaries and always carry `tenant_id`.
