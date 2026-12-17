# Diagram Inventory

**Document ID:** VAL-02
**Purpose:** Single index of diagram IDs, source files and export status. Regenerated/updated as each diagram is completed.
**Rule:** A diagram is "complete" only when its source renders successfully and both SVG and PNG exports exist.

---

## 1. Planned package

| Group | Description | Count | Format |
|---|---|---:|---|
| A | System architecture | 10 | Mermaid |
| B | UML class | 17 | PlantUML |
| C | Database ERD | 15 | Mermaid |
| D | UML sequence | 34 | Mermaid |
| E | UML activity | 15 | PlantUML |
| F | UML state machine | 15 | PlantUML |
| G | Security and data flow | 10 | Mermaid |
| H | Business process and financial | 10 | Mermaid |

Total: **126** diagram sources, plus 5 editable Draw.io files.

---

## 2. Completed diagrams

| ID | Title | Source | SVG | PNG | Status |
|---|---|---|---|---|---|
| A01 | Complete System Context Diagram | `01-architecture/system-context/A01-system-context.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A02 | High-Level System Architecture | `01-architecture/high-level-architecture/A02-high-level-architecture.mmd` | ✅ | ✅ | rendered 2026-12-15; editable `10-exports/drawio/A02-high-level-architecture.drawio` |
| A03 | Modular Monolith Architecture | `01-architecture/modular-architecture/A03-modular-monolith.mmd` | ✅ | ✅ | rendered 2026-12-15; corrected C ownership and re-rendered |
| A04 | Module Dependency Diagram | `01-architecture/modular-architecture/A04-module-dependency.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A05 | Tenant and Organization Hierarchy | `01-architecture/system-context/A05-tenant-organization-hierarchy.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A06 | Multi-Property Architecture | `01-architecture/multi-property-architecture/A06-multi-property.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A07 | User Access and Authorization Architecture | `01-architecture/system-context/A07-user-access-authorization.mmd` | ✅ | ✅ | rendered 2026-12-15; R-11/R-12 marked Proposed |
| A08 | External Integration Architecture | `01-architecture/integrations/A08-external-integration.mmd` | ✅ | ✅ | rendered 2026-12-15; R-05 exclusion shown |
| A09 | Event-Driven Communication Architecture | `01-architecture/integrations/A09-event-driven-communication.mmd` | ✅ | ✅ | rendered 2026-12-15; full event envelope shown |
| A10 | Production Deployment Architecture | `01-architecture/deployment/A10-production-deployment.mmd` | ✅ | ✅ | rendered 2026-12-15; editable `10-exports/drawio/A10-production-deployment.drawio` |
| B01 | Platform and SaaS Class Diagram | `02-uml/class-diagrams/B01-platform-and-saas.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B02 | Organization and Legal Entity Class Diagram | `02-uml/class-diagrams/B02-organization-and-legal-entities.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B03 | Property and Department Class Diagram | `02-uml/class-diagrams/B03-property-and-department.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B04 | Property and Legal Entity Mapping Class Diagram | `02-uml/class-diagrams/B04-property-and-legal-entity-mapping.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B05 | Property Settings and Department Role Scopes Class Diagram | `02-uml/class-diagrams/B05-property-settings-and-department-role-scopes.puml` | ✅ | ✅ | rendered 2026-12-16; `ScopedRoleAssignment` activated by R-12 (re-rendered 2026-12-17) |
| B06 | User, Membership and Role Class Diagram | `02-uml/class-diagrams/B06-user-membership-and-role.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B07 | Invitation and Session Class Diagram | `02-uml/class-diagrams/B07-invitation-and-session.puml` | ✅ | ✅ | rendered 2026-12-16; `UserSession` is the R-11 session design |
| B08 | Accommodation Unit and Room Type Class Diagram | `02-uml/class-diagrams/B08-accommodation-unit-and-room-type.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B09 | Rate Plan, Season and Rate Class Diagram | `02-uml/class-diagrams/B09-rate-plan-season-and-rate.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B10 | Reservation Lifecycle and Status Class Diagram | `02-uml/class-diagrams/B10-reservation-lifecycle-and-status.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B11 | Guest Profile and Folio Class Diagram | `02-uml/class-diagrams/B11-guest-profile-and-folio.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B12 | Restaurant Order and POS Class Diagram | `02-uml/class-diagrams/B12-restaurant-order-and-pos.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B13 | Meal Packages and Recipes Class Diagram | `02-uml/class-diagrams/B13-meal-packages-and-recipes.puml` | ✅ | ✅ | rendered 2026-12-16; R-20 version history with editable current |
| B14 | Inventory Item and Stock Movement Class Diagram | `02-uml/class-diagrams/B14-inventory-item-and-stock-movement.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B15 | Procurement and Supplier Class Diagram | `02-uml/class-diagrams/B15-procurement-and-supplier.puml` | ✅ | ✅ | rendered 2026-12-16 |
| B16 | Laundry Job, Linen and Provider Class Diagram | `02-uml/class-diagrams/B16-laundry-job-linen-and-provider.puml` | ✅ | ✅ | rendered 2026-12-16; R-21 condition states, R-22 provider |
| B17 | Finance Ledger and Accounting Book Class Diagram | `02-uml/class-diagrams/B17-finance-ledger-and-accounting-book.puml` | ✅ | ✅ | rendered 2026-12-16; final B-group diagram |
| C01 | Platform and Tenancy ERD | `03-database/erd/C01-platform-and-tenancy.mmd` | ✅ | ✅ | rendered 2026-12-16; first C-group ERD |
| C02 | Organization and Property ERD | `03-database/erd/C02-organization-and-property.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| C03 | Identity and Access ERD | `03-database/erd/C03-identity-and-access.mmd` | ✅ | ✅ | rendered 2026-12-16; R-12 confirmed 2026-12-17 |
| C04 | PMS Core ERD | `03-database/erd/C04-pms-core.mmd` | ✅ | ✅ | rendered 2026-12-16; R-13 lifecycle |
| C05 | Guests and Folios ERD | `03-database/erd/C05-guests-and-folios.mmd` | ✅ | ✅ | rendered 2026-12-16; derived balances |
| C06 | Restaurant and POS ERD | `03-database/erd/C06-restaurant-and-pos.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| C07 | Meal Packages and Recipes ERD | `03-database/erd/C07-meal-packages-and-recipes.mmd` | ✅ | ✅ | rendered 2026-12-16; R-20 versioning |
| C08 | Inventory ERD | `03-database/erd/C08-inventory.mmd` | ✅ | ✅ | rendered 2026-12-16; weighted-average v1 |
| C09 | Procurement and Suppliers ERD | `03-database/erd/C09-procurement-and-suppliers.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| C10 | Laundry ERD | `03-database/erd/C10-laundry.mmd` | ✅ | ✅ | rendered 2026-12-16; R-21 condition states, R-22 provider |
| C11 | Finance ERD | `03-database/erd/C11-finance.mmd` | ✅ | ✅ | rendered 2026-12-16; largest logical model (24 entities) |
| C12 | HR ERD | `03-database/erd/C12-hr.mmd` | ✅ | ✅ | rendered 2026-12-16; no employee-to-user link |
| C13 | Housekeeping and Maintenance ERD | `03-database/erd/C13-housekeeping-and-maintenance.mmd` | ✅ | ✅ | rendered 2026-12-16; authoritative room status |
| C14 | SaaS Billing ERD | `03-database/erd/C14-saas-billing.mmd` | ✅ | ✅ | rendered 2026-12-16; separate SaaS ledger |
| C15 | Integrations, Notifications and Audit ERD | `03-database/erd/C15-integrations-notifications-and-audit.mmd` | ✅ | ✅ | rendered 2026-12-16; final C-group ERD |
| D01 | Guest Check-in Sequence Diagram | `02-uml/sequence-diagrams/D01-guest-check-in.mmd` | ✅ | ✅ | rendered 2026-12-16; first D-group diagram |
| D02 | Guest Check-out Sequence Diagram | `02-uml/sequence-diagrams/D02-guest-check-out.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D03 | Reservation Creation and Confirmation Sequence Diagram | `02-uml/sequence-diagrams/D03-reservation-creation-and-confirmation.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D04 | Reservation Cancellation and No-show Sequence Diagram | `02-uml/sequence-diagrams/D04-reservation-cancellation-and-no-show.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D05 | Room Assignment and Move Sequence Diagram | `02-uml/sequence-diagrams/D05-room-assignment-and-move.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D06 | Folio Charge Posting Sequence Diagram | `02-uml/sequence-diagrams/D06-folio-charge-posting.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D07 | Folio Payment and Allocation Sequence Diagram | `02-uml/sequence-diagrams/D07-folio-payment-and-allocation.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D08 | Deposit Receipt and Application Sequence Diagram | `02-uml/sequence-diagrams/D08-deposit-receipt-and-application.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D09 | Refund Approval and Processing Sequence Diagram | `02-uml/sequence-diagrams/D09-refund-approval-and-processing.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D10 | Restaurant Order Lifecycle Sequence Diagram | `02-uml/sequence-diagrams/D10-restaurant-order-lifecycle.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D11 | Kitchen Ticket Preparation Sequence Diagram | `02-uml/sequence-diagrams/D11-kitchen-ticket-preparation.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D12 | Inventory Receipt from Goods Receipt Sequence Diagram | `02-uml/sequence-diagrams/D12-inventory-receipt-from-goods-receipt.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D13 | Stock Issue and Consumption Sequence Diagram | `02-uml/sequence-diagrams/D13-stock-issue-and-consumption.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D14 | Stock Count and Adjustment Sequence Diagram | `02-uml/sequence-diagrams/D14-stock-count-and-adjustment.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D15 | Purchase Request and Approval Sequence Diagram | `02-uml/sequence-diagrams/D15-purchase-request-and-approval.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D16 | Supplier Invoice and Three-Way Match Sequence Diagram | `02-uml/sequence-diagrams/D16-supplier-invoice-and-three-way-match.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D17 | Supplier Payment Request and Execution Sequence Diagram | `02-uml/sequence-diagrams/D17-supplier-payment-request-and-execution.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D18 | Journal Entry Posting Sequence Diagram | `02-uml/sequence-diagrams/D18-journal-entry-posting.mmd` | ✅ | ✅ | rendered 2026-12-16; immutable posted entries |
| D19 | Journal Reversal Sequence Diagram | `02-uml/sequence-diagrams/D19-journal-reversal.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D20 | Bank Reconciliation Sequence Diagram | `02-uml/sequence-diagrams/D20-bank-reconciliation.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D21 | Fixed Asset Acquisition and Depreciation Sequence Diagram | `02-uml/sequence-diagrams/D21-fixed-asset-acquisition-and-depreciation.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D22 | Linen Condition Change Sequence Diagram | `02-uml/sequence-diagrams/D22-linen-condition-change.mmd` | ✅ | ✅ | rendered 2026-12-16; R-21 states |
| D23 | Laundry Job Dispatch and Return Sequence Diagram | `02-uml/sequence-diagrams/D23-laundry-job-dispatch-and-return.mmd` | ✅ | ✅ | rendered 2026-12-16; R-22 provider |
| D24 | Housekeeping Room Status Update Sequence Diagram | `02-uml/sequence-diagrams/D24-housekeeping-room-status-update.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D25 | Maintenance Request to Work Order Sequence Diagram | `02-uml/sequence-diagrams/D25-maintenance-request-to-work-order.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D26 | HR Employee Onboarding Sequence Diagram | `02-uml/sequence-diagrams/D26-hr-employee-onboarding.mmd` | ✅ | ✅ | rendered 2026-12-16; no user link |
| D27 | Attendance Recording and Correction Sequence Diagram | `02-uml/sequence-diagrams/D27-attendance-recording-and-correction.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D28 | Leave Request and Balance Update Sequence Diagram | `02-uml/sequence-diagrams/D28-leave-request-and-balance-update.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D29 | Payroll Run Calculation and Posting Sequence Diagram | `02-uml/sequence-diagrams/D29-payroll-run-calculation-and-posting.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D30 | Employee Expense Reimbursement Sequence Diagram | `02-uml/sequence-diagrams/D30-employee-expense-reimbursement.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D31 | Subscription Change and SaaS Invoice Sequence Diagram | `02-uml/sequence-diagrams/D31-subscription-change-and-saas-invoice.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D32 | SaaS Payment and Allocation Sequence Diagram | `02-uml/sequence-diagrams/D32-saas-payment-and-allocation.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D33 | Outbox Event Dispatch and Retry Sequence Diagram | `02-uml/sequence-diagrams/D33-outbox-event-dispatch-and-retry.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| D34 | Tenant Provisioning and Invitation Sequence Diagram | `02-uml/sequence-diagrams/D34-tenant-provisioning-and-invitation.mmd` | ✅ | ✅ | rendered 2026-12-16; final D-group diagram |
| E01 | Reservation Booking Activity Diagram | `02-uml/activity-diagrams/E01-reservation-booking.puml` | ✅ | ✅ | rendered 2026-12-16; first E-group diagram |
| E02 | Guest Check-in Activity Diagram | `02-uml/activity-diagrams/E02-guest-check-in.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E03 | Guest Check-out Activity Diagram | `02-uml/activity-diagrams/E03-guest-check-out.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E04 | Reservation Cancellation Activity Diagram | `02-uml/activity-diagrams/E04-reservation-cancellation.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E05 | Housekeeping Cleaning Workflow Activity Diagram | `02-uml/activity-diagrams/E05-housekeeping-cleaning-workflow.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E06 | Restaurant Order Fulfilment Activity Diagram | `02-uml/activity-diagrams/E06-restaurant-order-fulfilment.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E07 | Stock Receipt and Put-away Activity Diagram | `02-uml/activity-diagrams/E07-stock-receipt-and-put-away.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E08 | Stock Issue and Consumption Activity Diagram | `02-uml/activity-diagrams/E08-stock-issue-and-consumption.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E09 | Stock Count and Adjustment Activity Diagram | `02-uml/activity-diagrams/E09-stock-count-and-adjustment.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E10 | Purchase Request to Purchase Order Activity Diagram | `02-uml/activity-diagrams/E10-purchase-request-to-purchase-order.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E11 | Supplier Invoice Three-Way Match Activity Diagram | `02-uml/activity-diagrams/E11-supplier-invoice-three-way-match.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E12 | Journal Entry Preparation and Posting Activity Diagram | `02-uml/activity-diagrams/E12-journal-entry-preparation-and-posting.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E13 | Tenant Provisioning Activity Diagram | `02-uml/activity-diagrams/E13-tenant-provisioning.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E14 | Platform Admin Operation Activity Diagram | `02-uml/activity-diagrams/E14-platform-admin-operation.puml` | ✅ | ✅ | rendered 2026-12-16 |
| E15 | Module Activation Activity Diagram | `02-uml/activity-diagrams/E15-module-activation.puml` | ✅ | ✅ | rendered 2026-12-16; final E-group diagram |
| F01 | Reservation State Machine Diagram | `02-uml/state-diagrams/F01-reservation-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16; first F-group diagram; R-13 |
| F02 | Folio State Machine Diagram | `02-uml/state-diagrams/F02-folio-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F03 | Sales Order State Machine Diagram | `02-uml/state-diagrams/F03-sales-order-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F04 | Linen Condition State Machine Diagram | `02-uml/state-diagrams/F04-linen-condition-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16; R-21 |
| F05 | Laundry Job State Machine Diagram | `02-uml/state-diagrams/F05-laundry-job-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16; R-22 |
| F06 | Stock Movement State Machine Diagram | `02-uml/state-diagrams/F06-stock-movement-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F07 | Purchase Order State Machine Diagram | `02-uml/state-diagrams/F07-purchase-order-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F08 | Supplier Invoice State Machine Diagram | `02-uml/state-diagrams/F08-supplier-invoice-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F09 | Journal Entry State Machine Diagram | `02-uml/state-diagrams/F09-journal-entry-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F10 | Financial Period State Machine Diagram | `02-uml/state-diagrams/F10-financial-period-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F11 | Tenant State Machine Diagram | `02-uml/state-diagrams/F11-tenant-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F12 | Subscription State Machine Diagram | `02-uml/state-diagrams/F12-subscription-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F13 | SaaS Invoice State Machine Diagram | `02-uml/state-diagrams/F13-saas-invoice-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F14 | SaaS Payment State Machine Diagram | `02-uml/state-diagrams/F14-saas-payment-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16 |
| F15 | Outbox Event State Machine Diagram | `02-uml/state-diagrams/F15-outbox-event-state-machine.puml` | ✅ | ✅ | rendered 2026-12-16; final F-group diagram |
| G01 | Tenant Isolation Data Flow Diagram | `05-security/tenant-isolation/G01-tenant-isolation.mmd` | ✅ | ✅ | rendered 2026-12-16; first G-group diagram |
| G02 | Authentication and Session Data Flow Diagram | `05-security/authentication/G02-authentication-and-session.mmd` | ✅ | ✅ | rendered 2026-12-16; R-11 confirmed, re-rendered 2026-12-17 |
| G03 | Authorization Decision Data Flow Diagram | `05-security/authorization/G03-authorization-decision.mmd` | ✅ | ✅ | rendered 2026-12-16; R-12 confirmed, re-rendered 2026-12-17 |
| G04 | Sensitive Action Approval Data Flow Diagram | `05-security/authorization/G04-sensitive-action-approval.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| G05 | Audit Trail Data Flow Diagram | `05-security/data-flow/G05-audit-trail.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| G06 | Backup and Recovery Data Flow Diagram | `05-security/backup-recovery/G06-backup-and-recovery.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| G07 | Secrets and Credentials Data Flow Diagram | `05-security/data-flow/G07-secrets-and-credentials.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| G08 | Data Classification and Retention Data Flow Diagram | `05-security/data-flow/G08-data-classification-and-retention.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| G09 | Financial Controls and Segregation of Duties Data Flow Diagram | `05-security/data-flow/G09-financial-controls-and-segregation-of-duties.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| G10 | PII and Guest Data Protection Data Flow Diagram | `05-security/data-flow/G10-pii-and-guest-data-protection.mmd` | ✅ | ✅ | rendered 2026-12-16; final G-group diagram |
| H01 | Reservation to Check-in Business Process Diagram | `04-business-processes/reservation/H01-reservation-to-check-in.mmd` | ✅ | ✅ | rendered 2026-12-16; first H-group diagram |
| H02 | Check-out to Folio Settlement Business Process Diagram | `04-business-processes/reservation/H02-check-out-to-folio-settlement.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H03 | Restaurant Service to Folio Charge Business Process Diagram | `04-business-processes/restaurant/H03-restaurant-service-to-folio-charge.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H04 | Procure to Pay Business Process Diagram | `04-business-processes/procurement/H04-procure-to-pay.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H05 | Monthly Financial Close Business Process Diagram | `04-business-processes/finance/H05-monthly-financial-close.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H06 | Payroll to Payment Business Process Diagram | `04-business-processes/hr/H06-payroll-to-payment.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H07 | Housekeeping Daily Operations Business Process Diagram | `04-business-processes/operations/H07-housekeeping-daily-operations.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H08 | Laundry Operations Business Process Diagram | `04-business-processes/laundry/H08-laundry-operations.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H09 | Group Consolidation Business Process Diagram | `04-business-processes/finance/H09-group-consolidation.mmd` | ✅ | ✅ | rendered 2026-12-16 |
| H10 | SaaS Subscription Billing Business Process Diagram | `04-business-processes/finance/H10-saas-subscription-billing.mmd` | ✅ | ✅ | rendered 2026-12-16; final H-group diagram |

PDF exports for all 126 diagrams are generated by `scripts/render-diagrams/export_pdfs.py` into `10-exports/pdf/` (one page per diagram, page size matched to the SVG viewBox).

All five planned Draw.io editable companions are complete, matching the proposed R-16 set: A02, A10, G04, G10 and H09.

---

## 3. Remaining work

- Owner sign-off of the open decisions (see `architecture-review.md`).

Everything else in the diagram, data dictionary, API and validation package is complete.
