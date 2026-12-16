# Glossary — Canonical Terms

**Document ID:** OV-04
**Status:** Controlled vocabulary. Use these exact terms in all diagrams, schemas, APIs and catalogs.

---

| Term | Definition |
|---|---|
| **Tenant** | The SaaS security and subscription boundary. All tenant-owned data carries `tenant_id` and is isolated by RLS and application authorization. |
| **Tenant currency** | The single currency configured for a tenant. All monetary amounts are stored in it; no FX conversion or rate table exists in v1 (R-07). |
| **Global user** | One identity per email address, independent of any single tenant (R-10). Referenced by `created_by`. |
| **Tenant membership** | The link between a global user and a tenant, holding that user's roles and property/department scope in that tenant. |
| **Tenant region** | The region code stored on the tenant record, used to route its data, backups and restores (R-15). |
| **Organization** | A business-management boundary inside a tenant. Supports parent-child relationships for hotel groups. |
| **Legal entity** | The accounting boundary. A tenant may have multiple legal entities; properties map explicitly to them. |
| **Property** | The operational boundary: a hotel, villa, resort or other site. |
| **Department** | An operational subunit of a property, e.g. housekeeping, restaurant, laundry. |
| **Accommodation unit** | Shared model for a room, villa or other bookable unit; specialized details hang off it. |
| **Rate plan** | A set of pricing rules applied to accommodation units, with seasonal rates and validity periods. |
| **Reservation** | A booking of an accommodation unit for a stay, with status and preserved price snapshot. |
| **Confirmed reservation** | A reservation in status `confirmed` or `checked_in` — the only statuses that block overlapping bookings for the same accommodation unit (R-13). |
| **Guest profile** | Person record with history, independent of a single reservation. |
| **Folio** | The guest's running account of charges and payments for a stay. |
| **Deposit** | An advance payment recorded against a reservation or folio and accounted for per policy. |
| **Meal package** | A predefined combination of menu items. The current package is editable in place and every change appends a revision (R-20). |
| **Meal package revision** | An append-only snapshot of a meal package's price and content after an edit; used to resolve what was current at ordering time (R-20). |
| **Recipe version** | An immutable snapshot of ingredients and quantities used by a menu item or package at a point in time. |
| **Kitchen ticket** | The kitchen's instruction record derived from an order or order item. |
| **Stock movement** | An immutable posted inventory event: receipt, issue, transfer, adjustment or consumption. |
| **Weighted-average cost** | Initial inventory valuation method; FIFO is a future option. |
| **Batch** | A traceable stock lot with optional expiry date. |
| **Accounting book** | The ledger context to which every journal entry belongs. |
| **Financial period** | A protected accounting time boundary; closed periods cannot be silently changed. In v1 periods are calendar months within a fixed 1 January–31 December year (R-08). |
| **Journal entry** | A balanced set of journal lines owned exclusively by Finance. |
| **Tax code** | Tenant-defined identifier for a tax rule set, with configurable rate and effective dates. No jurisdiction-specific values are seeded (R-09). |
| **Tax rule** | A configured rule that determines how a tax code applies, including compound-tax relationships. Rates are data, never code. |
| **Intercompany elimination** | Consolidation adjustment removing balances/transactions between legal entities. |
| **Consolidation** | Aggregation of organization/property financials into group statements. |
| **Linen** | Inventory-category items tracked by quantity and explicit condition state in the native laundry module (R-21). |
| **Linen condition** | One of `clean`, `used`, `soiled`, `damaged`, `missing` or `discarded`, stored on linen batches/job lines; no QR/RFID (R-21). |
| **Laundry provider** | Native record for an outsourced laundry service, optionally linked to a Procurement supplier for AP/payment (R-22). |
| **Laundry job** | A unit of internal or outsourced laundry work with items, batch and state. |
| **Domain event** | An immutable fact published after a transaction, using the standard event envelope. |
| **Transactional outbox** | A table written in the same transaction as business data; a worker publishes its events reliably. |
| **Outbox event** | One row in `integrations.outbox_event` using the standard event envelope; consumers deduplicate on `event_id`. |
| **Idempotent consumer** | A consumer that safely processes a duplicate event without duplicating effects. |
| **Read model** | An approved projection used by Reporting; Reporting does not write to operational tables. |
| **RLS** | PostgreSQL Row-Level Security: database-level tenant isolation. |
| **RBAC** | Role-Based Access Control: permissions resolved from roles assigned to users. |
| **SaaS subscription** | The platform billing agreement, separate from hotel guest billing and operational accounting. |
| **SaaS invoice** | A platform invoice from `billing` for base, property, module and usage charges; never a hotel folio or finance document. |
| **Billing period** | A fixed calendar month used to aggregate SaaS usage and issue SaaS invoices; distinct from `finance.financial_period` (R-08). |
| **Usage record** | One row per billable business event (e.g. `reservation.confirmed`), used for usage-based SaaS charges and aggregated monthly by tenant, property and metric (R-14). |
| **Webhook delivery** | One row per outbox event and webhook endpoint; consumers deduplicate on `(event_id, endpoint_id)`. |
| **Notification template** | Tenant-defined email or SMS template used to create a notification. |
| **Platform audit log** | Append-only audit record for tenant or platform-level actions. |
| **Diagram ID** | Unique identifier such as `A01`, `B07`, `C11`, `H10`, used in filenames, inventory and cross-references. |
| **Source file** | The single maintained `.mmd`, `.puml` or `.drawio` file for a diagram. |
| **Export** | Generated SVG, PNG, PDF or Draw.io output in `10-exports/`; never hand-edited. |
