# Logical Model — Finance and Accounting (C11)

**Document ID:** DB-11
**Status:** Logical model for review. ERD C11 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This schema owns accounting books, calendar periods, chart of accounts, tax configuration, journals/ledger, AP/AR, cash/bank, reconciliation, cost centres, budgets, fixed assets, depreciation, intercompany transactions and consolidation eliminations. Other modules send approved interfaces/events; they never write finance tables directly. R-07 fixes one currency per tenant with no FX tables. R-08 fixes a 1 January–31 December year with 12 monthly periods. R-09 requires generic tenant-defined tax codes and compound rules with no seeded jurisdictions or hardcoded rates. P&L, balance sheet and cash flow are derived reporting read models; no operational report table is created here (R-18 remains proposed).

---

## 1. `finance.accounting_book`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id`; accounting boundary |
| `code` | `varchar(40)` | Yes | Unique within legal entity |
| `name` | `varchar(160)` | Yes | — |
| `book_type` | `varchar(30)` | Yes | `operational`, `consolidation`, `intercompany` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_accounting_book_code (tenant_id, legal_entity_id, code)`; `uq_accounting_book_tenant_id (tenant_id, id)` for composite FKs; `ck_accounting_book_type`; `ck_accounting_book_status`.
**Indexes:** primary key; `ix_accounting_book_entity (tenant_id, legal_entity_id)`; `ix_accounting_book_code (tenant_id, legal_entity_id, code)`.
**Relationships:** N:1 legal entity; 1:N periods, journals, invoices, budgets and assets.
**Business rules:** Resolves `guests.folio.accounting_book_id`. A book belongs to exactly one legal entity; a property posts to the book of its active legal-entity mapping (DB-02). Consolidation and intercompany books are separate from operational books.

---

## 2. `finance.financial_period`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `year` | `integer` | Yes | Calendar year |
| `month` | `integer` | Yes | 1–12 |
| `start_date` | `date` | Yes | First day of the month |
| `end_date` | `date` | Yes | Last day of the month |
| `status` | `varchar(20)` | Yes | `open`, `closed`, `locked` |
| `closed_at` | `timestamptz` | No | — |
| `closed_by` | `uuid` | No | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `closed_by → identity.user(id)`.
**Constraints:** `uq_financial_period (tenant_id, accounting_book_id, year, month)`; `uq_financial_period_tenant_id (tenant_id, id)` for composite FKs; `uq_financial_period_scope_id (tenant_id, accounting_book_id, id)`; `ck_financial_period_month (month BETWEEN 1 AND 12)`; `ck_financial_period_dates (start_date <= end_date AND EXTRACT(YEAR FROM start_date) = year AND EXTRACT(MONTH FROM start_date) = month)`; `ck_period_close (status = 'open' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL))`; `ck_financial_period_status`.
**Indexes:** primary key; `ix_financial_period_book (tenant_id, accounting_book_id, year, month)`; `ix_financial_period_status (tenant_id, status)`.
**Relationships:** N:1 accounting book; 1:N journals, reconciliations, budgets, depreciation and eliminations.
**Business rules:** R-08 is encoded here: 12 monthly periods per calendar year, no custom starts and no 13th period. Closed and locked periods reject new postings; reopening requires an audited administrative action, not a silent edit.

---

## 3. `finance.account`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_account_id` | `uuid` | No | Null for a top-level account |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `account_type` | `varchar(30)` | Yes | `asset`, `liability`, `equity`, `revenue`, `expense` |
| `is_control` | `boolean` | Yes | Default `false` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, parent_account_id) → finance.account(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_account_code (tenant_id, code)`; `uq_account_tenant_id (tenant_id, id)` for composite FKs; `ck_account_no_self_parent (parent_account_id <> id)`; `ck_account_type`; `ck_account_status`.
**Indexes:** primary key; `ix_account_parent (tenant_id, parent_account_id)`; `ix_account_code (tenant_id, code)`; `ix_account_type (tenant_id, account_type)`.
**Relationships:** self-referencing 1:N; 1:N journal lines, budgets and supplier invoice lines.
**Business rules:** The chart of accounts is tenant-wide; legal-entity and property context are carried by books and journal lines. Parent-child cycles are rejected by application logic. Resolves `procurement.supplier_invoice_line.expense_account_id`.

---

## 4. `finance.cost_center`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | No | Null = tenant-wide cost centre |
| `department_id` | `uuid` | No | Null = not department-specific |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`.
**Constraints:** `uq_cost_center_code (tenant_id, code)`; `uq_cost_center_tenant_id (tenant_id, id)` for composite FKs; `ck_cost_center_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_cost_center_property (tenant_id, property_id)`; `ix_cost_center_code (tenant_id, code)`.
**Relationships:** N:1 optional property/department; 1:N journal lines and budgets.
**Business rules:** Cost centres support profitability reporting without creating reporting tables. A department-specific cost centre cannot reference a department in another property.

---

## 5. `finance.deposit_policy`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `recognition_rule` | `varchar(40)` | Yes | `deferred_revenue`, `customer_deposit_liability`, `other` |
| `is_liability` | `boolean` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** none beyond `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_deposit_policy_code (tenant_id, code)`; `uq_deposit_policy_tenant_id (tenant_id, id)`; `ck_deposit_policy_status`.
**Indexes:** primary key; `ix_deposit_policy_code (tenant_id, code)`.
**Relationships:** referenced by `guests.deposit.deposit_policy_code` through application validation.
**Business rules:** Resolves the DB-05 deposit-policy catalog item (BR-ACC-07). Codes are tenant-defined; no jurisdiction-specific accounting rule is hardcoded (R-09).

---

## 6. `finance.tax_code`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** none beyond `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_tax_code_code (tenant_id, code)`; `uq_tax_code_tenant_id (tenant_id, id)` for composite FKs; `ck_tax_code_status`.
**Indexes:** primary key; `ix_tax_code_code (tenant_id, code)`.
**Relationships:** 1:N rules; 1:N compound components; referenced by PMS, Restaurant, Meal Packages, Procurement and Guest folios.
**Business rules:** Resolves all deferred `finance.tax_code` FKs in DB-04/05/06/07/09/10. No jurisdiction templates are seeded and no rate is implied by the code (R-09). Transaction lines snapshot the applied rate, not the current rule.

---

## 7. `finance.tax_rule`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `tax_code_id` | `uuid` | Yes | FK → `finance.tax_code.id` |
| `rate` | `numeric(12,6)` | Yes | Fraction of taxable base |
| `calculation_order` | `integer` | Yes | — |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_tax_rule (tenant_id, tax_code_id, effective_from, calculation_order)`; `uq_tax_rule_tenant_id (tenant_id, id)` for composite FKs; `ck_tax_rule_rate (rate >= 0)`; `ck_tax_rule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_tax_rule_status`.
**Indexes:** primary key; `ix_tax_rule_code (tenant_id, tax_code_id, effective_from)`; `ix_tax_rule_effective (tenant_id, effective_from, effective_to)`.
**Relationships:** N:1 tax code; 1:N compound components.
**Business rules:** Rates are tenant data and remain editable with effective dating; historical transaction snapshots are never recalculated. A rule created in C11 is used by all modules through the same tax-code reference.

---

## 8. `finance.tax_component`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `tax_rule_id` | `uuid` | Yes | Parent rule |
| `component_tax_code_id` | `uuid` | Yes | FK → `finance.tax_code.id` |
| `calculation_order` | `integer` | Yes | — |
| `base_includes_prior_components` | `boolean` | Yes | Default `false` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, tax_rule_id) → finance.tax_rule(tenant_id, id)`; `(tenant_id, component_tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_tax_component (tenant_id, tax_rule_id, calculation_order)`; `ck_tax_component_order (calculation_order > 0)`.
**Indexes:** primary key; `ix_tax_component_rule (tenant_id, tax_rule_id, calculation_order)`; `ix_tax_component_code (tenant_id, component_tax_code_id)`.
**Relationships:** N:1 parent tax rule; N:1 component tax code.
**Business rules:** Implements compound-tax configuration from R-09. Application logic resolves components in `calculation_order` and snapshots each result on the transaction line. No component is hardcoded.

---

## 9. `finance.journal_entry`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `journal_number` | `varchar(40)` | Yes | Unique within book |
| `posting_date` | `date` | Yes | — |
| `description` | `text` | No | — |
| `source_module` | `varchar(40)` | Yes | `pms`, `guests`, `restaurant`, `procurement`, `inventory`, `laundry`, `hr`, `finance`, `other` |
| `source_id` | `uuid` | No | Aggregate id in owning module; not a DB FK |
| `idempotency_key` | `varchar(120)` | Yes | Unique per source module |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `reversed` |
| `reversal_of_journal_entry_id` | `uuid` | No | Self FK for corrections |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, accounting_book_id, financial_period_id) → finance.financial_period(tenant_id, accounting_book_id, id)`; `(tenant_id, reversal_of_journal_entry_id) → finance.journal_entry(tenant_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_journal_number (tenant_id, accounting_book_id, journal_number)`; `uq_journal_idempotency (tenant_id, source_module, idempotency_key)`; `uq_journal_entry_tenant_id (tenant_id, id)` for composite FKs; `uq_journal_entry_scope_id (tenant_id, accounting_book_id, id)`; `ck_journal_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_journal_no_self_reversal (reversal_of_journal_entry_id <> id)`; `ck_journal_entry_status`. Application-enforced invariant: sum of debit amounts equals sum of credit amounts before posting (BR-ACC-03).
**Indexes:** primary key; `ix_journal_book_date (tenant_id, accounting_book_id, posting_date)`; `ix_journal_period (tenant_id, financial_period_id)`; `ix_journal_source (tenant_id, source_module, source_id)`.
**Relationships:** N:1 book/period, optional reversed entry; 1:N lines.
**Business rules:** Posting requires an open period and a balanced set of lines. Posted entries and lines are immutable by trigger plus application policy; corrections use a new reversal or adjustment entry (BR-ACC-04, DB-00 §7). Closed periods reject new postings (BR-ACC-05).

---

## 10. `finance.journal_line`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | — |
| `journal_entry_id` | `uuid` | Yes | FK → `finance.journal_entry.id` |
| `line_no` | `integer` | Yes | — |
| `account_id` | `uuid` | Yes | FK → `finance.account.id` |
| `cost_center_id` | `uuid` | No | FK → `finance.cost_center.id` |
| `property_id` | `uuid` | No | FK → `property.property.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `debit_amount` | `numeric(18,4)` | Yes | Default `0` |
| `credit_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_code_id` | `uuid` | No | FK → `finance.tax_code.id` |
| `tax_rate` | `numeric(12,6)` | No | Snapshot, never re-read |
| `tax_amount` | `numeric(18,4)` | No | Snapshot, tenant currency |
| `description` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `(tenant_id, account_id) → finance.account(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_journal_line (tenant_id, journal_entry_id, line_no)`; `uq_journal_line_tenant_id (tenant_id, id)` for composite FKs; `ck_journal_line_balance (debit_amount >= 0 AND credit_amount >= 0 AND ((debit_amount > 0 AND credit_amount = 0) OR (credit_amount > 0 AND debit_amount = 0)))`; `ck_journal_line_tax (tax_code_id IS NULL OR (tax_rate IS NOT NULL AND tax_rate >= 0))`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_journal_line_entry (tenant_id, journal_entry_id, line_no)`; `ix_journal_line_account (tenant_id, account_id, created_at DESC)`; `ix_journal_line_cost_center (tenant_id, cost_center_id)`.
**Relationships:** N:1 entry/book/account; N:1 optional cost centre/property/department/tax code; 1:N laundry exceptions.
**Business rules:** Resolves `laundry.linen_exception.finance_journal_line_id`. A line is immutable once its entry is posted. Tax rate and amount are snapshots (DB-00 §6); property/department carry profitability context.

---

## 11. `finance.ap_invoice`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `invoice_number` | `varchar(80)` | Yes | Supplier's number |
| `invoice_date` | `date` | Yes | — |
| `due_date` | `date` | No | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `balance_amount` | `numeric(18,4)` | Yes | Derived from payment allocations |
| `status` | `varchar(20)` | Yes | `open`, `partially_paid`, `paid`, `void` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_ap_invoice_number (tenant_id, supplier_id, invoice_number)`; `uq_ap_invoice_tenant_id (tenant_id, id)` for composite FKs; `ck_ap_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_ap_invoice_amounts (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount)`; `ck_ap_invoice_status`.
**Indexes:** primary key; `ix_ap_invoice_supplier (tenant_id, supplier_id)`; `ix_ap_invoice_book (tenant_id, accounting_book_id, invoice_date)`; `ix_ap_invoice_status (tenant_id, status)`.
**Relationships:** N:1 property/legal entity/book/supplier/journal; 1:N payment allocations.
**Business rules:** Resolves `procurement.supplier_invoice.finance_ap_invoice_id`. Created from an approved Procurement interface; AP journal is posted here only. Payment allocations reduce `balance_amount`; void requires an unposted invoice or a reversal.

---

## 12. `finance.ar_invoice`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `folio_id` | `uuid` | No | FK → `guests.folio.id` |
| `customer_type` | `varchar(30)` | Yes | `guest`, `company`, `other` |
| `invoice_number` | `varchar(80)` | Yes | Unique within property |
| `invoice_date` | `date` | Yes | — |
| `due_date` | `date` | No | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `balance_amount` | `numeric(18,4)` | Yes | Derived from payment allocations |
| `status` | `varchar(20)` | Yes | `open`, `partially_paid`, `paid`, `void` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, folio_id) → guests.folio(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_ar_invoice_number (tenant_id, property_id, invoice_number)`; `uq_ar_invoice_tenant_id (tenant_id, id)` for composite FKs; `ck_ar_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_ar_invoice_amounts (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount)`; `ck_ar_invoice_status`.
**Indexes:** primary key; `ix_ar_invoice_property (tenant_id, property_id, invoice_date)`; `ix_ar_invoice_folio (tenant_id, folio_id)`; `ix_ar_invoice_status (tenant_id, status)`.
**Relationships:** N:1 property/legal entity/book/optional folio/journal; 1:N payment allocations.
**Business rules:** May be created when a folio closes, through the approved PMS interface (BR-INT-03). No external invoicing platform or payment gateway is used. Applied taxes are snapshotted on the source folio lines.

---

## 13. `finance.bank_account`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `bank_name` | `varchar(160)` | Yes | — |
| `account_number_masked` | `varchar(40)` | Yes | Masked; no full account number stored |
| `account_type` | `varchar(30)` | Yes | `checking`, `savings`, `cash`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_bank_account_number (tenant_id, legal_entity_id, account_number_masked)`; `uq_bank_account_tenant_id (tenant_id, id)` for composite FKs; `ck_bank_account_type`; `ck_bank_account_status`.
**Indexes:** primary key; `ix_bank_account_entity (tenant_id, legal_entity_id)`.
**Relationships:** N:1 legal entity; 1:N payments and reconciliations.
**Business rules:** Stores only masked references; no card data, bank credentials or external bank-feed integration. A bank account belongs to one legal entity.

---

## 14. `finance.payment`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_type` | `varchar(20)` | Yes | `ap`, `ar`, `deposit`, `refund` |
| `direction` | `varchar(20)` | Yes | `inbound`, `outbound` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `bank_account_id` | `uuid` | No | FK → `finance.bank_account.id` |
| `supplier_id` | `uuid` | No | FK → `procurement.supplier.id` |
| `folio_payment_id` | `uuid` | No | FK → `guests.folio_payment.id` |
| `accounting_book_id` | `uuid` | No | FK → `finance.accounting_book.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `paid_at` | `timestamptz` | Yes | — |
| `reference` | `varchar(120)` | No | Internal/payment reference; no card data |
| `status` | `varchar(20)` | Yes | `draft`, `approved`, `posted`, `void` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `source_module` | `varchar(40)` | Yes | `procurement`, `guests`, `finance`, `other` |
| `source_id` | `uuid` | No | Request id in owning module |
| `idempotency_key` | `varchar(120)` | Yes | Unique per source module |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, bank_account_id) → finance.bank_account(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, folio_payment_id) → guests.folio_payment(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_payment_idempotency (tenant_id, source_module, idempotency_key)`; `uq_payment_tenant_id (tenant_id, id)` for composite FKs; `ck_payment_amount (amount > 0)`; `ck_payment_direction ((payment_type IN ('ap','refund') AND direction = 'outbound') OR (payment_type IN ('ar','deposit') AND direction = 'inbound'))`; `ck_payment_post (status <> 'posted' OR journal_entry_id IS NOT NULL)`; `ck_payment_status`.
**Indexes:** primary key; `ix_payment_entity (tenant_id, legal_entity_id, paid_at DESC)`; `ix_payment_supplier (tenant_id, supplier_id)`; `ix_payment_source (tenant_id, source_module, source_id)`.
**Relationships:** N:1 legal entity, optional bank/supplier/folio payment/book/journal; 1:N allocations.
**Business rules:** Resolves `procurement.supplier_payment_request.finance_payment_id`. Finance alone executes payments; no external payment gateway or bank API is integrated. Posted payments are immutable; void/reversal uses a new journal entry.

---

## 15. `finance.payment_allocation`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_id` | `uuid` | Yes | FK → `finance.payment.id` |
| `ap_invoice_id` | `uuid` | No | FK → `finance.ap_invoice.id` |
| `ar_invoice_id` | `uuid` | No | FK → `finance.ar_invoice.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `allocated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, payment_id) → finance.payment(tenant_id, id)`; `(tenant_id, ap_invoice_id) → finance.ap_invoice(tenant_id, id)`; `(tenant_id, ar_invoice_id) → finance.ar_invoice(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_allocation_target ((ap_invoice_id IS NOT NULL AND ar_invoice_id IS NULL) OR (ap_invoice_id IS NULL AND ar_invoice_id IS NOT NULL))`; `ck_allocation_amount (amount > 0)`; expression unique `uq_payment_allocation (tenant_id, payment_id, COALESCE(ap_invoice_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(ar_invoice_id, '00000000-0000-0000-0000-000000000000'::uuid))`.
**Indexes:** primary key; `ix_allocation_payment (tenant_id, payment_id)`; `ix_allocation_ap (tenant_id, ap_invoice_id)`; `ix_allocation_ar (tenant_id, ar_invoice_id)`.
**Relationships:** N:1 payment and one AP or AR invoice.
**Business rules:** Allocations are immutable; corrections use reversal payments and new allocations. Sum of allocations for a payment must not exceed its amount, and for an invoice must not exceed its outstanding balance. Invoice balance is derived from allocations.

---

## 16. `finance.bank_reconciliation`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `bank_account_id` | `uuid` | Yes | FK → `finance.bank_account.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `statement_date` | `date` | Yes | — |
| `statement_balance` | `numeric(18,4)` | Yes | Tenant currency |
| `book_balance` | `numeric(18,4)` | Yes | Tenant currency |
| `difference_amount` | `numeric(18,4)` | Yes | `statement_balance - book_balance` |
| `status` | `varchar(20)` | Yes | `draft`, `reconciled`, `disputed` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, bank_account_id) → finance.bank_account(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_bank_reconciliation (tenant_id, bank_account_id, statement_date)`; `ck_bank_reconciliation_difference (difference_amount = statement_balance - book_balance)`; `ck_bank_reconciliation_status`.
**Indexes:** primary key; `ix_reconciliation_account (tenant_id, bank_account_id, statement_date DESC)`; `ix_reconciliation_period (tenant_id, financial_period_id)`.
**Relationships:** N:1 bank account/period.
**Business rules:** Supports cash/bank reconciliation with manually entered or internally imported statement balances. No external bank integration is modelled. A status of `reconciled` requires zero difference, enforced by application logic.

---

## 17. `finance.budget`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `cost_center_id` | `uuid` | No | FK → `finance.cost_center.id` |
| `account_id` | `uuid` | No | FK → `finance.account.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `draft`, `approved`, `closed` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `(tenant_id, account_id) → finance.account(tenant_id, id)`.
**Constraints:** expression unique `uq_budget (tenant_id, accounting_book_id, financial_period_id, COALESCE(cost_center_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(account_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_budget_amount (amount >= 0)`; `ck_budget_status`.
**Indexes:** primary key; `ix_budget_book (tenant_id, accounting_book_id)`; `ix_budget_period (tenant_id, financial_period_id)`.
**Relationships:** N:1 book/period, optional cost centre/account.
**Business rules:** Budgets are planning values, never postings. Actual amounts are compared against journal lines grouped by period, cost centre and account in an approved read model.

---

## 18. `finance.asset_category`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `useful_life_months` | `integer` | Yes | — |
| `depreciation_method` | `varchar(30)` | Yes | `straight_line`, `none` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** none beyond `tenant_id → tenancy.tenant(id)`.
**Constraints:** `uq_asset_category_code (tenant_id, code)`; `uq_asset_category_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_category_life (useful_life_months >= 0)`; `ck_asset_category_method`; `ck_asset_category_status`.
**Indexes:** primary key; `ix_asset_category_code (tenant_id, code)`.
**Relationships:** 1:N assets.
**Business rules:** Depreciation policy is tenant-defined data; no country-specific useful life is seeded. `none` means no periodic depreciation is generated.

---

## 19. `finance.asset`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `asset_number` | `varchar(60)` | Yes | Unique within tenant |
| `category_id` | `uuid` | Yes | FK → `finance.asset_category.id` |
| `property_id` | `uuid` | No | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `acquisition_date` | `date` | Yes | — |
| `acquisition_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `accumulated_depreciation` | `numeric(18,4)` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `in_service`, `disposed`, `written_off` |
| `journal_entry_id` | `uuid` | No | Acquisition/disposal journal |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, category_id) → finance.asset_category(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_asset_number (tenant_id, asset_number)`; `uq_asset_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_costs (acquisition_cost >= 0 AND accumulated_depreciation >= 0 AND accumulated_depreciation <= acquisition_cost)`; `ck_asset_status`.
**Indexes:** primary key; `ix_asset_category (tenant_id, category_id)`; `ix_asset_property (tenant_id, property_id)`; `ix_asset_book (tenant_id, accounting_book_id)`.
**Relationships:** N:1 category, optional property, legal entity, book, journal; 1:N depreciation rows.
**Business rules:** The asset master is separate from the Maintenance asset register (module L); Maintenance tracks work/condition, Finance tracks cost and depreciation. Disposal or write-off posts a journal and does not delete history.

---

## 20. `finance.asset_depreciation`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `asset_id` | `uuid` | Yes | FK → `finance.asset.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `accumulated_amount` | `numeric(18,4)` | Yes | After this row |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `status` | `varchar(20)` | Yes | `planned`, `posted`, `reversed` |
| `posted_at` | `timestamptz` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, asset_id) → finance.asset(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_asset_depreciation (tenant_id, asset_id, financial_period_id)`; `uq_asset_depreciation_tenant_id (tenant_id, id)`; `ck_depreciation_amount (amount > 0 AND accumulated_amount >= amount)`; `ck_depreciation_post (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_at IS NOT NULL))`; `ck_depreciation_status`.
**Indexes:** primary key; `ix_depreciation_asset (tenant_id, asset_id, financial_period_id)`; `ix_depreciation_period (tenant_id, financial_period_id)`.
**Relationships:** N:1 asset/period/journal.
**Business rules:** Straight-line amounts are derived from `asset_category.useful_life_months` and `asset.acquisition_cost`. Posting creates a journal in the asset's book; a reversal creates a new row with `status = 'reversed'`, never an edit to a posted row.

---

## 21. `finance.consolidation_group`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | Root organization; FK → `organization.organization.id` |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, organization_id) → organization.organization(tenant_id, id)`.
**Constraints:** `uq_consolidation_group_code (tenant_id, code)`; `uq_consolidation_group_tenant_id (tenant_id, id)` for composite FKs; `ck_consolidation_group_status`.
**Indexes:** primary key; `ix_consolidation_group_org (tenant_id, organization_id)`.
**Relationships:** N:1 root organization; 1:N members; 1:N eliminations.
**Business rules:** Defines the aggregation boundary for group statements (BR-ACC-01). It does not store P&L or balance-sheet figures; those are reporting read models.

---

## 22. `finance.consolidation_group_member`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `consolidation_group_id` | `uuid` | Yes | FK → `finance.consolidation_group.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, consolidation_group_id) → finance.consolidation_group(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`.
**Constraints:** `uq_group_member (tenant_id, consolidation_group_id, legal_entity_id, effective_from)`; `ck_group_member_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_group_member_group (tenant_id, consolidation_group_id)`; `ix_group_member_entity (tenant_id, legal_entity_id)`.
**Relationships:** N:1 group/legal entity.
**Business rules:** Membership is effective-dated and never edited in place. A legal entity may belong to one active group at a time, enforced by application logic.

---

## 23. `finance.intercompany_transaction`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `from_legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `to_legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `property_id` | `uuid` | No | FK → `property.property.id` |
| `transaction_date` | `date` | Yes | — |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `eliminated` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, from_legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, to_legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_intercompany_transaction_tenant_id (tenant_id, id)` for composite FKs; `ck_intercompany_entities (from_legal_entity_id <> to_legal_entity_id)`; `ck_intercompany_amount (amount > 0)`; `ck_intercompany_status`.
**Indexes:** primary key; `ix_intercompany_from (tenant_id, from_legal_entity_id, transaction_date)`; `ix_intercompany_to (tenant_id, to_legal_entity_id, transaction_date)`.
**Relationships:** N:1 legal entities, optional property/journal; 1:N eliminations.
**Business rules:** Implements BR-ACC-02. Each side posts in its own book; group reporting eliminates the pair through `finance.elimination_entry`. No cross-tenant transaction is representable.

---

## 24. `finance.elimination_entry`

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `consolidation_group_id` | `uuid` | Yes | FK → `finance.consolidation_group.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `intercompany_transaction_id` | `uuid` | No | FK → `finance.intercompany_transaction.id` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `reversed` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, consolidation_group_id) → finance.consolidation_group(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `(tenant_id, intercompany_transaction_id) → finance.intercompany_transaction(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_elimination_entry (tenant_id, consolidation_group_id, financial_period_id, COALESCE(intercompany_transaction_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_elimination_amount (amount > 0)`; `ck_elimination_status`.
**Indexes:** primary key; `ix_elimination_group (tenant_id, consolidation_group_id, financial_period_id)`; `ix_elimination_intercompany (tenant_id, intercompany_transaction_id)`.
**Relationships:** N:1 group/period, optional intercompany transaction/journal.
**Business rules:** Implements BR-ACC-09. Elimination journals are posted to a consolidation book and remain immutable; a reversal creates a new row. P&L, balance sheet and cash flow are derived from these posted books in reporting read models, not from tables in this schema.

---

## 25. Review checklist for C11

- [x] Resolves all deferred finance FKs from DB-04, DB-05, DB-06, DB-07, DB-09 and DB-10: `tax_code`, `accounting_book`, `account`, `ap_invoice`, `payment` and `journal_line`.
- [x] Resolves the DB-05 `deposit_policy_code` catalog item.
- [x] R-08 applied: calendar year, 12 monthly periods, closed/locked protection.
- [x] R-09 applied: generic tax codes, effective-dated rates and compound components; no seeded jurisdictions or hardcoded rates.
- [x] R-07 applied: single tenant currency; no FX tables or external FX provider.
- [x] Posted journals and lines are immutable; corrections use reversal/adjustment entries (BR-ACC-04).
- [x] Journal balance and period protection are enforced before posting (BR-ACC-03/05).
- [x] Legal entity is the accounting boundary through books; property context is carried on journals and invoices (BR-ACC-06, DB-02).
- [x] AP, AR, cash/bank, reconciliation, cost centres, budgets, assets, depreciation, intercompany and eliminations are covered.
- [x] Finance alone posts journals and payments; no external payment gateway or bank integration is introduced (BR-INT-05).
- [x] P&L, balance sheet and cash flow remain derived read models; no operational report table is created (R-18 proposed).
- [ ] Entity names approved before C11 ERD is drawn.
