# Constraint Catalog

**Document ID:** DD-01
**Status:** Generated from the logical models. Do not edit by hand; run `python3 scripts/generate-documentation/generate_constraint_index_catalogs.py`.

Every constraint declared in the logical models, grouped by entity. Names are the stable logical identifiers used before physical DDL is written.

Entities with entries: **200** · Total entries: **200**

## `billing.billing_period`

- _DB-14_: `uq_billing_period (tenant_id, year, month)`; `uq_billing_period_tenant_id (tenant_id, id)` for composite FKs; `ck_billing_period_month (month BETWEEN 1 AND 12)`; `ck_billing_period_lock (status <> 'locked' OR locked_at IS NOT NULL)`; `ck_billing_period_close (status <> 'closed' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL))`; `ck_billing_period_status`.

## `billing.usage_rate`

- _DB-14_: expression unique `uq_usage_rate (tenant_id, metric_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `uq_usage_rate_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_rate_amount (unit_price_amount >= 0)`; `ck_usage_rate_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_usage_rate_status`. Application-enforced invariant: only billable metrics from `platform.usage_metric` may have an active rate.

## `billing.usage_record`

- _DB-14_: `uq_usage_record_event (tenant_id, event_id)`; `uq_usage_record_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_record_quantity (quantity > 0)`; `ck_usage_record_exclude (status <> 'excluded' OR exclusion_reason IS NOT NULL)`; `ck_usage_record_status`. Application-enforced invariants: `event_type` must equal `platform.usage_metric.event_type`; the metric must be billable; `billing_period_id` is derived from `occurred_at` in the tenant timezone; an `excluded` record does not enter a summary.

## `billing.usage_summary`

- _DB-14_: expression unique `uq_usage_summary (tenant_id, billing_period_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), metric_id)`; `uq_usage_summary_tenant_id (tenant_id, id)` for composite FKs; `ck_usage_summary_totals (event_count >= 0 AND quantity >= 0 AND rate_snapshot >= 0 AND amount >= 0)`; `ck_usage_summary_finalize (status IN ('draft','finalized','billed','credited'))`; `ck_usage_summary_billed (status NOT IN ('billed','credited') OR (finalized_at IS NOT NULL AND billed_at IS NOT NULL))`. Application-enforced invariant: sums match included, non-excluded `billing.usage_record` rows for the same period, metric and property bucket.

## `billing.usage_adjustment`

- _DB-14_: `uq_usage_adjustment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_usage_adjustment_reference (tenant_id, reference) WHERE reference IS NOT NULL`; `ck_usage_adjustment_nonzero (delta_quantity <> 0 OR amount <> 0)`; `ck_usage_adjustment_applied (status <> 'applied' OR applied_invoice_line_id IS NOT NULL)`; `ck_usage_adjustment_status`.

## `billing.saas_tax_rule`

- _DB-14_: `uq_saas_tax_rule (tenant_id, code, effective_from)`; `uq_saas_tax_rule_tenant_id (tenant_id, id)` for composite FKs; `ck_saas_tax_rate (rate >= 0)`; `ck_saas_tax_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_saas_tax_rule_status`.

## `billing.saas_invoice`

- _DB-14_: `uq_saas_invoice_number (tenant_id, invoice_number)`; `uq_saas_invoice_tenant_id (tenant_id, id)` for composite FKs; `uq_saas_invoice_scope_id (tenant_id, billing_period_id, id)` for composite FKs; partial unique `uq_saas_regular_invoice_period (tenant_id, subscription_id, billing_period_id) WHERE invoice_type = 'regular'`; `ck_saas_invoice_type`; `ck_saas_invoice_dates (due_date IS NULL OR due_date >= issue_date)`; `ck_saas_invoice_amounts (subtotal_amount >= 0 AND tax_amount >= 0 AND amount_paid >= 0 AND total_amount = subtotal_amount + tax_amount AND balance_amount = total_amount - amount_paid AND balance_amount >= 0)`; `ck_saas_invoice_issue (status = 'draft' OR issued_at IS NOT NULL)`; `ck_saas_invoice_paid (status <> 'paid' OR (paid_at IS NOT NULL AND balance_amount = 0))`; `ck_saas_invoice_void (status <> 'void' OR voided_at IS NOT NULL)`; `ck_saas_invoice_status`.

## `billing.saas_invoice_line`

- _DB-14_: `uq_saas_invoice_line_tenant_id (tenant_id, id)` for composite FKs; `uq_saas_invoice_line (tenant_id, invoice_id, line_no)`; partial unique `uq_invoice_usage_summary (tenant_id, usage_summary_id) WHERE line_type = 'usage'`; `ck_saas_invoice_line_type`; `ck_saas_invoice_line_totals (quantity >= 0 AND unit_rate >= 0 AND tax_rate >= 0 AND tax_amount >= 0)`; `ck_saas_invoice_line_service_dates (service_end_date IS NULL OR service_start_date IS NULL OR service_end_date >= service_start_date)`; application-enforced invariant: `amount = quantity * unit_rate` except for `credit` and `usage_adjustment` lines, and line sources match `line_type` (`base` has no source, `property_fee` requires `source_property_id`, `module_fee` requires `source_module_id`, `usage`/`usage_adjustment` requires `usage_summary_id`).

## `billing.saas_payment`

- _DB-14_: `uq_saas_payment_number (tenant_id, payment_number)`; `uq_saas_payment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_saas_payment_provider_reference (tenant_id, provider, provider_reference) WHERE provider_reference IS NOT NULL`; `ck_saas_payment_amount (amount > 0)`; `ck_saas_payment_settled (status NOT IN ('succeeded','reconciled','refunded') OR paid_at IS NOT NULL)`; `ck_saas_payment_failure (status <> 'failed' OR failure_reason IS NOT NULL)`; `ck_saas_payment_status`.

## `billing.saas_payment_allocation`

- _DB-14_: `uq_payment_allocation (tenant_id, payment_id, invoice_id)`; `uq_saas_payment_allocation_tenant_id (tenant_id, id)` for composite FKs; `ck_saas_payment_allocation_amount (amount > 0)`.

## `finance.accounting_book`

- _DB-11_: `uq_accounting_book_code (tenant_id, legal_entity_id, code)`; `uq_accounting_book_tenant_id (tenant_id, id)` for composite FKs; `ck_accounting_book_type`; `ck_accounting_book_status`.

## `finance.financial_period`

- _DB-11_: `uq_financial_period (tenant_id, accounting_book_id, year, month)`; `uq_financial_period_tenant_id (tenant_id, id)` for composite FKs; `uq_financial_period_scope_id (tenant_id, accounting_book_id, id)`; `ck_financial_period_month (month BETWEEN 1 AND 12)`; `ck_financial_period_dates (start_date <= end_date AND EXTRACT(YEAR FROM start_date) = year AND EXTRACT(MONTH FROM start_date) = month)`; `ck_period_close (status = 'open' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL))`; `ck_financial_period_status`.

## `finance.account`

- _DB-11_: `uq_account_code (tenant_id, code)`; `uq_account_tenant_id (tenant_id, id)` for composite FKs; `ck_account_no_self_parent (parent_account_id <> id)`; `ck_account_type`; `ck_account_status`.

## `finance.cost_center`

- _DB-11_: `uq_cost_center_code (tenant_id, code)`; `uq_cost_center_tenant_id (tenant_id, id)` for composite FKs; `ck_cost_center_status`. Application-enforced invariant: `department_id` requires `property_id`.

## `finance.deposit_policy`

- _DB-11_: `uq_deposit_policy_code (tenant_id, code)`; `uq_deposit_policy_tenant_id (tenant_id, id)`; `ck_deposit_policy_status`.

## `finance.tax_code`

- _DB-11_: `uq_tax_code_code (tenant_id, code)`; `uq_tax_code_tenant_id (tenant_id, id)` for composite FKs; `ck_tax_code_status`.

## `finance.tax_rule`

- _DB-11_: `uq_tax_rule (tenant_id, tax_code_id, effective_from, calculation_order)`; `uq_tax_rule_tenant_id (tenant_id, id)` for composite FKs; `ck_tax_rule_rate (rate >= 0)`; `ck_tax_rule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_tax_rule_status`.

## `finance.tax_component`

- _DB-11_: `uq_tax_component (tenant_id, tax_rule_id, calculation_order)`; `ck_tax_component_order (calculation_order > 0)`.

## `finance.journal_entry`

- _DB-11_: `uq_journal_number (tenant_id, accounting_book_id, journal_number)`; `uq_journal_idempotency (tenant_id, source_module, idempotency_key)`; `uq_journal_entry_tenant_id (tenant_id, id)` for composite FKs; `uq_journal_entry_scope_id (tenant_id, accounting_book_id, id)`; `ck_journal_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_journal_no_self_reversal (reversal_of_journal_entry_id <> id)`; `ck_journal_entry_status`. Application-enforced invariant: sum of debit amounts equals sum of credit amounts before posting (BR-ACC-03).

## `finance.journal_line`

- _DB-11_: `uq_journal_line (tenant_id, journal_entry_id, line_no)`; `uq_journal_line_tenant_id (tenant_id, id)` for composite FKs; `ck_journal_line_balance (debit_amount >= 0 AND credit_amount >= 0 AND ((debit_amount > 0 AND credit_amount = 0) OR (credit_amount > 0 AND debit_amount = 0)))`; `ck_journal_line_tax (tax_code_id IS NULL OR (tax_rate IS NOT NULL AND tax_rate >= 0))`. Application-enforced invariant: `department_id` requires `property_id`.

## `finance.ap_invoice`

- _DB-11_: `uq_ap_invoice_number (tenant_id, supplier_id, invoice_number)`; `uq_ap_invoice_tenant_id (tenant_id, id)` for composite FKs; `ck_ap_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_ap_invoice_amounts (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount)`; `ck_ap_invoice_status`.

## `finance.ar_invoice`

- _DB-11_: `uq_ar_invoice_number (tenant_id, property_id, invoice_number)`; `uq_ar_invoice_tenant_id (tenant_id, id)` for composite FKs; `ck_ar_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_ar_invoice_amounts (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount)`; `ck_ar_invoice_status`.

## `finance.bank_account`

- _DB-11_: `uq_bank_account_number (tenant_id, legal_entity_id, account_number_masked)`; `uq_bank_account_tenant_id (tenant_id, id)` for composite FKs; `ck_bank_account_type`; `ck_bank_account_status`.

## `finance.payment`

- _DB-11_: `uq_payment_idempotency (tenant_id, source_module, idempotency_key)`; `uq_payment_tenant_id (tenant_id, id)` for composite FKs; `ck_payment_amount (amount > 0)`; `ck_payment_direction ((payment_type IN ('ap','refund') AND direction = 'outbound') OR (payment_type IN ('ar','deposit') AND direction = 'inbound'))`; `ck_payment_post (status <> 'posted' OR journal_entry_id IS NOT NULL)`; `ck_payment_status`.

## `finance.payment_allocation`

- _DB-11_: `ck_allocation_target ((ap_invoice_id IS NOT NULL AND ar_invoice_id IS NULL) OR (ap_invoice_id IS NULL AND ar_invoice_id IS NOT NULL))`; `ck_allocation_amount (amount > 0)`; expression unique `uq_payment_allocation (tenant_id, payment_id, COALESCE(ap_invoice_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(ar_invoice_id, '00000000-0000-0000-0000-000000000000'::uuid))`.

## `finance.bank_reconciliation`

- _DB-11_: `uq_bank_reconciliation (tenant_id, bank_account_id, statement_date)`; `ck_bank_reconciliation_difference (difference_amount = statement_balance - book_balance)`; `ck_bank_reconciliation_status`.

## `finance.budget`

- _DB-11_: expression unique `uq_budget (tenant_id, accounting_book_id, financial_period_id, COALESCE(cost_center_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(account_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_budget_amount (amount >= 0)`; `ck_budget_status`.

## `finance.asset_category`

- _DB-11_: `uq_asset_category_code (tenant_id, code)`; `uq_asset_category_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_category_life (useful_life_months >= 0)`; `ck_asset_category_method`; `ck_asset_category_status`.

## `finance.asset`

- _DB-11_: `uq_asset_number (tenant_id, asset_number)`; `uq_asset_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_costs (acquisition_cost >= 0 AND accumulated_depreciation >= 0 AND accumulated_depreciation <= acquisition_cost)`; `ck_asset_status`.

## `finance.asset_depreciation`

- _DB-11_: `uq_asset_depreciation (tenant_id, asset_id, financial_period_id)`; `uq_asset_depreciation_tenant_id (tenant_id, id)`; `ck_depreciation_amount (amount > 0 AND accumulated_amount >= amount)`; `ck_depreciation_post (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_at IS NOT NULL))`; `ck_depreciation_status`.

## `finance.consolidation_group`

- _DB-11_: `uq_consolidation_group_code (tenant_id, code)`; `uq_consolidation_group_tenant_id (tenant_id, id)` for composite FKs; `ck_consolidation_group_status`.

## `finance.consolidation_group_member`

- _DB-11_: `uq_group_member (tenant_id, consolidation_group_id, legal_entity_id, effective_from)`; `ck_group_member_dates (effective_to IS NULL OR effective_to >= effective_from)`.

## `finance.intercompany_transaction`

- _DB-11_: `uq_intercompany_transaction_tenant_id (tenant_id, id)` for composite FKs; `ck_intercompany_entities (from_legal_entity_id <> to_legal_entity_id)`; `ck_intercompany_amount (amount > 0)`; `ck_intercompany_status`.

## `finance.elimination_entry`

- _DB-11_: expression unique `uq_elimination_entry (tenant_id, consolidation_group_id, financial_period_id, COALESCE(intercompany_transaction_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_elimination_amount (amount > 0)`; `ck_elimination_status`.

## `guests.guest_profile`

- _DB-05_: `uq_guest_profile_user (tenant_id, user_id)`; `uq_guest_profile_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_guest_id_document (tenant_id, id_type, id_number) WHERE id_number IS NOT NULL`; `ck_guest_status`. Application-enforced invariant: `individual` requires a name, `company` requires `company_name`.

## `guests.reservation_guest`

- _DB-05_: `uq_reservation_guest (tenant_id, reservation_id, guest_profile_id)`; `ck_reservation_guest_role`.

## `guests.folio`

- _DB-05_: `uq_folio_code (tenant_id, property_id, code)`; `uq_folio_tenant_id (tenant_id, id)`; `uq_folio_scope_id (tenant_id, property_id, id)`. Application-enforced invariant: `status = 'closed'` if and only if `closed_at IS NOT NULL`; `cancelled` folios also record `closed_at`.

## `guests.folio_authorization`

- _DB-05_: `uq_folio_authorization (tenant_id, folio_id, guest_profile_id, module_code)`; `ck_authorization_dates (valid_to IS NULL OR valid_to >= valid_from)`; `ck_authorization_amount (max_amount IS NULL OR max_amount >= 0)`; `ck_authorization_status`.

## `guests.folio_line`

- _DB-05_: `uq_folio_line_idempotency (tenant_id, folio_id, idempotency_key)`; `uq_folio_line_tenant_id (tenant_id, id)`; `uq_folio_line_scope_id (tenant_id, property_id, id)`; `ck_folio_line_amounts (quantity > 0 AND unit_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0)`; `ck_folio_line_no_self_reversal (reversal_of_line_id <> id)`; `ck_folio_line_status`.

## `guests.folio_line_tax`

- _DB-05_: `uq_folio_line_tax (tenant_id, folio_line_id, tax_code_id, calculation_order)`; `ck_folio_line_tax_amount (tax_amount >= 0 AND tax_rate >= 0)`.

## `guests.deposit`

- _DB-05_: `uq_deposit_tenant_id (tenant_id, id)` for composite FKs; `ck_deposit_amount (amount > 0)`; `ck_deposit_dates (applied_at IS NULL OR applied_at >= received_at)`; `ck_deposit_refund (status <> 'refunded' OR refunded_at IS NOT NULL)`; `ck_deposit_status`.

## `guests.folio_payment`

- _DB-05_: `uq_folio_payment_idempotency (tenant_id, folio_id, idempotency_key)`; `uq_folio_payment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_payment_per_deposit (tenant_id, deposit_id) WHERE status = 'captured' AND deposit_id IS NOT NULL`; `ck_folio_payment_amount (amount > 0)`; `ck_folio_payment_status`.

## `guests.payment_allocation`

- _DB-05_: `ck_payment_allocation_amount (amount > 0)`. Application-enforced invariant: payment and line belong to the same folio.

## `guests.refund`

- _DB-05_: `ck_refund_amount (amount > 0)`; `ck_refund_target (payment_id IS NOT NULL OR deposit_id IS NOT NULL)`; `ck_refund_status`. Application-enforced invariant: `approved`, `processed` and `rejected` require `approved_by`; `processed` also requires `processed_at`.

## `hr.employee`

- _DB-12_: `uq_employee_number (tenant_id, employee_number)`; `uq_employee_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_employee_work_email (tenant_id, work_email) WHERE work_email IS NOT NULL`; `ck_employee_dates (termination_date IS NULL OR termination_date >= hire_date)`; `ck_employee_termination (status = 'terminated' OR termination_date IS NULL)`; `ck_employee_status`. Application-enforced invariant: `department_id` requires `property_id`.

## `hr.position`

- _DB-12_: `uq_position_code (tenant_id, code)`; `uq_position_tenant_id (tenant_id, id)` for composite FKs; `ck_position_status`.

## `hr.employment_contract`

- _DB-12_: `uq_employment_contract_number (tenant_id, employee_id, contract_number)`; `uq_employment_contract_tenant_id (tenant_id, id)` for composite FKs; `ck_contract_dates (end_date IS NULL OR end_date >= start_date)`; `ck_contract_amounts (base_salary_amount >= 0 AND (work_hours_per_week IS NULL OR work_hours_per_week >= 0))`; partial unique `uq_employee_active_contract (tenant_id, employee_id) WHERE status = 'active'`; `ck_contract_status`.

## `hr.employee_assignment`

- _DB-12_: expression unique `uq_employee_assignment (tenant_id, employee_id, property_id, COALESCE(department_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(position_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `uq_employee_assignment_tenant_id (tenant_id, id)` for composite FKs; `ck_assignment_dates (effective_to IS NULL OR effective_to >= effective_from)`; partial unique `uq_employee_primary_assignment (tenant_id, employee_id) WHERE assignment_type = 'primary' AND status = 'active'`; `ck_assignment_status`. Application-enforced invariant: `department_id` requires `property_id`.

## `hr.shift`

- _DB-12_: `uq_shift_code (tenant_id, property_id, code)`; `uq_shift_tenant_id (tenant_id, id)` for composite FKs; `uq_shift_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_shift_time (start_time <> end_time)`; `ck_shift_minutes (break_minutes >= 0 AND grace_minutes >= 0)`; `ck_shift_status`. Application-enforced invariant: `department_id` requires `property_id`.

## `hr.shift_assignment`

- _DB-12_: `uq_shift_assignment (tenant_id, employee_id, shift_id, effective_from)`; `uq_shift_assignment_tenant_id (tenant_id, id)` for composite FKs; `ck_shift_assignment_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_recurrence_rule`; `ck_shift_assignment_status`. Application-enforced invariant: `department_id` requires `property_id`.

## `hr.attendance_record`

- _DB-12_: expression unique `uq_attendance (tenant_id, employee_id, work_date, COALESCE(shift_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `uq_attendance_tenant_id (tenant_id, id)` for composite FKs; `ck_attendance_times (clock_out_at IS NULL OR clock_in_at IS NULL OR clock_out_at >= clock_in_at)`; `ck_attendance_hours (hours_worked >= 0 AND overtime_hours >= 0 AND break_minutes >= 0)`; `ck_attendance_no_self_replace (replaced_by_id <> id)`; `ck_attendance_status`. Application-enforced invariant: `status = 'completed'` requires both clock times.

## `hr.leave_type`

- _DB-12_: `uq_leave_type_code (tenant_id, code)`; `uq_leave_type_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_entitlement (default_entitlement_days >= 0)`; `ck_leave_accrual_rule`; `ck_leave_type_status`.

## `hr.leave_balance`

- _DB-12_: `uq_leave_balance (tenant_id, employee_id, leave_type_id, year)`; `uq_leave_balance_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_balance_days (opening_days >= 0 AND accrued_days >= 0 AND used_days >= 0 AND closing_days >= 0 AND closing_days = opening_days + accrued_days - used_days)`.

## `hr.leave_request`

- _DB-12_: `uq_leave_request_number (tenant_id, request_number)`; `uq_leave_request_tenant_id (tenant_id, id)` for composite FKs; `ck_leave_request_dates (end_date >= start_date AND days_requested > 0)`; `ck_leave_request_approval (status IN ('approved','rejected','taken') OR (approved_by IS NULL AND approved_at IS NULL))`; `ck_leave_request_reject (status <> 'rejected' OR rejection_reason IS NOT NULL)`; `ck_leave_request_status`; partial GiST exclusion `ex_leave_no_overlap` on `(tenant_id, employee_id, daterange(start_date, end_date + 1, '[)') WITH &&) WHERE status IN ('approved','taken')` (requires `btree_gist`).

## `hr.leave_transaction`

- _DB-12_: `ck_leave_transaction_days (days <> 0)`; `ck_leave_transaction_type`; `uq_leave_transaction_reference (tenant_id, reference, transaction_type, days) WHERE reference IS NOT NULL`.

## `hr.payroll_component`

- _DB-12_: `uq_payroll_component_code (tenant_id, code)`; `uq_payroll_component_tenant_id (tenant_id, id)` for composite FKs; `ck_payroll_component_type`; `ck_payroll_calculation_type`; `ck_payroll_component_status`.

## `hr.employee_compensation`

- _DB-12_: `uq_employee_compensation (tenant_id, employee_id, payroll_component_id, effective_from)`; `uq_employee_compensation_tenant_id (tenant_id, id)` for composite FKs; `ck_compensation_value ((amount IS NOT NULL AND percentage IS NULL) OR (amount IS NULL AND percentage IS NOT NULL))`; `ck_compensation_amount (amount IS NULL OR amount >= 0)`; `ck_compensation_percentage (percentage IS NULL OR percentage >= 0)`; `ck_compensation_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_employee_compensation_status`.

## `hr.payroll_run`

- _DB-12_: `uq_payroll_run_number (tenant_id, legal_entity_id, run_number)`; `uq_payroll_run_tenant_id (tenant_id, id)` for composite FKs; `uq_payroll_run_scope_id (tenant_id, accounting_book_id, id)`; `ck_payroll_run_dates (period_start <= period_end)`; `ck_payroll_run_amounts (total_gross >= 0 AND total_deductions >= 0 AND total_net >= 0 AND total_net = total_gross - total_deductions)`; `ck_payroll_run_post (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_payroll_run_status`. Application-enforced invariant: `period_start` and `period_end` fall inside the selected `finance.financial_period`.

## `hr.payroll_run_line`

- _DB-12_: `uq_payroll_run_line (tenant_id, payroll_run_id, employee_id)`; `uq_payroll_run_line_tenant_id (tenant_id, id)` for composite FKs; `ck_payroll_line_amounts (gross_amount >= 0 AND deductions_amount >= 0 AND net_amount >= 0 AND net_amount = gross_amount - deductions_amount)`; `ck_payroll_line_post (status <> 'posted' OR journal_line_id IS NOT NULL)`; `ck_payroll_line_status`. Application-enforced invariant: `department_id` requires `property_id`.

## `hr.payroll_line_detail`

- _DB-12_: `uq_payroll_line_detail (tenant_id, payroll_run_line_id, payroll_component_id)`; `ck_payroll_detail_amount (amount >= 0 AND (quantity IS NULL OR quantity >= 0) AND (rate IS NULL OR rate >= 0))`.

## `hr.expense_category`

- _DB-12_: `uq_expense_category_code (tenant_id, code)`; `uq_expense_category_tenant_id (tenant_id, id)` for composite FKs; `ck_expense_category_status`.

## `hr.employee_expense`

- _DB-12_: `uq_employee_expense_number (tenant_id, expense_number)`; `uq_expense_tenant_id (tenant_id, id)` for composite FKs; `uq_expense_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_expense_amount (total_amount >= 0)`; `ck_expense_submit (status = 'draft' OR submitted_at IS NOT NULL)`; `ck_expense_approve (status IN ('approved','reimbursed') OR (approved_by IS NULL AND approved_at IS NULL))`; `ck_expense_reimburse (status <> 'reimbursed' OR (payment_id IS NOT NULL AND journal_entry_id IS NOT NULL))`; `ck_expense_status`.

## `hr.employee_expense_line`

- _DB-12_: `uq_expense_line (tenant_id, expense_id, line_no)`; `ck_expense_line_amount (amount >= 0 AND tax_amount >= 0)`; `ck_expense_line_tax (tax_code_id IS NULL OR tax_rate IS NOT NULL)`. Application-enforced invariant: `requires_receipt` on the category requires `receipt_reference`.

## `identity.user`

- _DB-03_: `uq_user_email` on `(lower(email))`; `ck_user_status`.

## `identity.user_credential`

- _DB-03_: `uq_user_credential_user (user_id)`; `ck_credential_failed_attempts (failed_attempts >= 0)`.

## `identity.password_reset_token`

- _DB-03_: `uq_password_reset_token_hash (token_hash)`; `ck_password_reset_expiry (expires_at > created_at)`.

## `identity.tenant_membership`

- _DB-03_: `uq_membership (tenant_id, user_id)`; `uq_membership_tenant_id (tenant_id, id)`; `uq_membership_scope_id (tenant_id, id, user_id)` for composite FKs; `ck_membership_status`.

## `identity.role`

- _DB-03_: `uq_role_code (tenant_id, code)`; `uq_role_tenant_id (tenant_id, id)`; `ck_role_status`.

## `identity.permission`

- _DB-03_: `uq_permission_code (code)`.

## `identity.role_permission`

- _DB-03_: `uq_role_permission (tenant_id, role_id, permission_id)`.

## `identity.tenant_membership_role`

- _DB-03_: `uq_membership_role (tenant_id, membership_id, role_id)`; `ck_membership_role_status`; `ck_membership_role_revocation (status = 'inactive' OR revoked_at IS NULL)`.

## `identity.tenant_invitation`

- _DB-03_: `uq_invitation_token_hash (token_hash)`; partial unique `uq_invitation_pending (tenant_id, email) WHERE status = 'pending'`; `ck_invitation_status`; `ck_invitation_expiry (expires_at > created_at)`. Application-enforced invariant: `status = 'accepted'` if and only if `accepted_at IS NOT NULL`.

## `identity.scoped_role_assignment`

- _DB-03_: `ck_scoped_role_target (property_id IS NOT NULL OR department_id IS NOT NULL)`; `ck_scoped_role_department (department_id IS NULL OR property_id IS NOT NULL)`; `ck_scoped_role_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_scoped_role_status`; partial unique `uq_scoped_role_active (tenant_id, membership_id, role_id, property_id, department_id) WHERE status = 'active' AND effective_to IS NULL`.

## `identity.user_session`

- _DB-03_: `uq_session_refresh_token (refresh_token_hash)`; `uq_session_jti (access_token_jti)`; `ck_session_expiry (expires_at > created_at)`.

## `identity.sensitive_action_approval`

- _DB-03_: `uq_approval_tenant_id (tenant_id, id)` for composite FKs; `ck_approval_status`; `ck_approval_dates (decided_at IS NULL OR decided_at >= requested_at)`. Application-enforced invariant: `status IN ('approved','rejected')` requires both `approved_by` and `decided_at`.

## `integrations.outbox_event`

- _DB-15_: `uq_outbox_event (tenant_id, event_id)`; `uq_outbox_event_tenant_id (tenant_id, id)` for composite FKs; `ck_outbox_event_version (event_version > 0)`; `ck_outbox_event_attempts (attempts >= 0)`; `ck_outbox_event_status (status IN ('pending','published','failed','dead_letter'))`; `ck_outbox_event_published (status <> 'published' OR published_at IS NOT NULL)`; `ck_outbox_event_dead_letter (status <> 'dead_letter' OR dead_letter_reason IS NOT NULL)`; `ck_outbox_event_retry (status <> 'failed' OR next_attempt_at IS NOT NULL)`.

## `integrations.outbox_dead_letter`

- _DB-15_: `uq_outbox_dead_letter_event (tenant_id, event_id)`; `uq_outbox_dead_letter_tenant_id (tenant_id, id)` for composite FKs.

## `integrations.integration_connection`

- _DB-15_: `uq_integration_connection (tenant_id, provider, name)`; `uq_integration_connection_tenant_id (tenant_id, id)` for composite FKs.

## `integrations.webhook_endpoint`

- _DB-15_: `uq_webhook_endpoint_url (tenant_id, endpoint_url)`; `uq_webhook_endpoint_tenant_id (tenant_id, id)` for composite FKs; `ck_webhook_endpoint_secret (is_active = false OR secret_ref IS NOT NULL)`.

## `integrations.webhook_delivery`

- _DB-15_: `uq_webhook_delivery (tenant_id, event_id, endpoint_id)`; `uq_webhook_delivery_tenant_id (tenant_id, id)` for composite FKs; `ck_webhook_delivery_status (status IN ('pending','succeeded','failed'))`; `ck_webhook_delivery_attempts (attempts >= 0)`.

## `integrations.integration_log`

- _DB-15_: `uq_integration_log (tenant_id, integration_connection_id, action, occurred_at)`; `uq_integration_log_tenant_id (tenant_id, id)` for composite FKs; `ck_integration_log_status (status IN ('success','failure'))`; `ck_integration_log_target ((target_type IS NULL) OR (target_id IS NOT NULL))`.

## `integrations.background_job`

- _DB-15_: `uq_background_job (tenant_id, job_type)`; `uq_background_job_tenant_id (tenant_id, id)` for composite FKs; `ck_background_job_status (status IN ('active','inactive'))`.

## `notifications.notification_template`

- _DB-15_: `uq_notification_template_code (tenant_id, code)`; `uq_notification_template_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_template_channel (channel IN ('email','sms'))`.

## `notifications.notification`

- _DB-15_: `uq_notification_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_status (status IN ('draft','queued','sent','failed','dead_letter'))`.

## `notifications.notification_delivery`

- _DB-15_: `uq_notification_delivery (tenant_id, notification_id, channel)`; `uq_notification_delivery_tenant_id (tenant_id, id)` for composite FKs; `ck_notification_delivery_status (status IN ('pending','sent','failed','dead_letter'))`; `ck_notification_delivery_attempts (attempts >= 0)`; `ck_notification_delivery_dead_letter (status <> 'dead_letter' OR error_reason IS NOT NULL)`.

## `audit.platform_audit_log`

- _DB-15_: `ck_platform_audit_result (result IN ('success','failure'))`; application-enforced: `actor_id` is required for tenant-scoped or resource-scoped actions.

## `inventory.category`

- _DB-08_: `uq_category_code (tenant_id, code)`; `uq_category_tenant_id (tenant_id, id)`; `ck_category_no_self_parent (parent_category_id <> id)`; `ck_category_status`.

## `inventory.uom`

- _DB-08_: `uq_uom_code (tenant_id, code)`; `uq_uom_tenant_id (tenant_id, id)` for composite FKs; `ck_uom_status`.

## `inventory.uom_conversion`

- _DB-08_: `uq_uom_conversion (tenant_id, from_uom_id, to_uom_id, effective_from)`; `ck_uom_conversion (from_uom_id <> to_uom_id AND factor > 0)`; `ck_uom_conversion_dates (effective_to IS NULL OR effective_to >= effective_from)`.

## `inventory.item`

- _DB-08_: expression unique `uq_item_code (tenant_id, COALESCE(property_id, '00000000-0000-0000-0000-000000000000'::uuid), code)`; `uq_item_tenant_id (tenant_id, id)` for composite FKs; `uq_item_scope_id (tenant_id, property_id, id)`; `ck_item_valuation_method`; `ck_item_tracking (is_expiry_tracked = false OR is_batch_tracked = true)`; `ck_item_costs (standard_cost IS NULL OR standard_cost >= 0)`.

## `inventory.warehouse`

- _DB-08_: `uq_warehouse_code (tenant_id, property_id, code)`; `uq_warehouse_tenant_id (tenant_id, id)`; `uq_warehouse_scope_id (tenant_id, property_id, id)`; `ck_warehouse_type`; `ck_warehouse_status`.

## `inventory.location`

- _DB-08_: `uq_location_code (tenant_id, warehouse_id, code)`; `uq_location_tenant_id (tenant_id, id)`; `uq_location_scope_id (tenant_id, property_id, id)`; `ck_location_status`.

## `inventory.batch`

- _DB-08_: `uq_batch_number (tenant_id, item_id, batch_number)`; `uq_batch_tenant_id (tenant_id, id)` for composite FKs; `uq_batch_scope_id (tenant_id, property_id, id)`; `ck_batch_status`.

## `inventory.stock_movement`

- _DB-08_: `uq_stock_movement_idempotency (tenant_id, source_module, idempotency_key)`; `uq_stock_movement_tenant_id (tenant_id, id)` for composite FKs; `uq_stock_movement_scope_id (tenant_id, property_id, id)`; `ck_movement_quantity (quantity <> 0)`; `ck_movement_cost (unit_cost >= 0)`; `ck_movement_balance_effect ((movement_type IN ('receipt','transfer_in') AND quantity > 0) OR (movement_type IN ('issue','transfer_out','consumption') AND quantity < 0) OR movement_type IN ('adjustment','count_adjustment','reversal'))`; `ck_movement_no_self_reversal (reversal_of_movement_id <> id)`.

## `inventory.stock_balance`

- _DB-08_: expression unique `uq_stock_balance (tenant_id, item_id, warehouse_id, COALESCE(location_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(batch_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_balance_cost (average_cost >= 0)`.

## `inventory.cost_layer`

- _DB-08_: `uq_cost_layer_receipt (tenant_id, receipt_movement_id)`; `uq_cost_layer_tenant_id (tenant_id, id)`; `ck_cost_layer_quantity (quantity_opening > 0 AND quantity_remaining >= 0 AND quantity_remaining <= quantity_opening)`; `ck_cost_layer_cost (unit_cost >= 0)`.

## `inventory.stock_count`

- _DB-08_: `uq_stock_count_number (tenant_id, warehouse_id, count_number)`; `uq_stock_count_scope_id (tenant_id, property_id, id)`; `ck_stock_count_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_stock_count_status`.

## `inventory.stock_count_line`

- _DB-08_: expression unique `uq_stock_count_line (tenant_id, stock_count_id, item_id, COALESCE(location_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(batch_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_count_line_quantity (counted_quantity >= 0 AND system_quantity >= 0 AND unit_cost >= 0)`.

## `inventory.reorder_rule`

- _DB-08_: `ck_reorder_quantities (reorder_level >= 0 AND reorder_quantity > 0)`; `ck_reorder_status`.

## `laundry.linen_condition`

- _DB-10_: primary key `code`; `ck_linen_condition_terminal ((code = 'discarded') = is_terminal)`.

## `laundry.linen_condition_transition`

- _DB-10_: `uq_linen_condition_transition (from_code, to_code)`; `ck_linen_transition_not_self (from_code <> to_code)`.

## `laundry.linen_type`

- _DB-10_: `uq_linen_type_code (tenant_id, code)`; `uq_linen_type_tenant_id (tenant_id, id)` for composite FKs; `ck_linen_type_status`.

## `laundry.linen_batch`

- _DB-10_: `uq_linen_batch_number (tenant_id, linen_type_id, batch_number)`; `uq_linen_batch_scope_id (tenant_id, property_id, id)`; `ck_linen_batch_quantity (quantity >= 0)`.

## `laundry.provider`

- _DB-10_: `uq_provider_code (tenant_id, code)`; `uq_provider_tenant_id (tenant_id, id)` for composite FKs; `ck_provider_turnaround (turnaround_days IS NULL OR turnaround_days >= 0)`; `ck_provider_status`.

## `laundry.provider_price`

- _DB-10_: `uq_provider_price (tenant_id, provider_id, linen_type_id, effective_from)`; `ck_provider_price_amount (unit_price >= 0)`; `ck_provider_price_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_provider_price_status`.

## `laundry.job`

- _DB-10_: `uq_laundry_job_number (tenant_id, property_id, job_number)`; `uq_laundry_job_scope_id (tenant_id, property_id, id)`; `ck_job_provider ((service_mode = 'outsourced' AND provider_id IS NOT NULL) OR (service_mode = 'internal' AND provider_id IS NULL))`; `ck_job_dispatch (dispatch_at IS NULL OR collected_at IS NULL OR dispatch_at >= collected_at)`; `ck_job_receive (received_at IS NULL OR dispatch_at IS NULL OR received_at >= dispatch_at)`; `ck_job_cost (total_cost >= 0)`; `ck_laundry_job_status`.

## `laundry.job_line`

- _DB-10_: `uq_laundry_job_line (tenant_id, job_id, line_no)`; `uq_laundry_job_line_scope_id (tenant_id, property_id, id)`; `ck_job_line_amounts (quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_job_line_status`.

## `laundry.job_event`

- _DB-10_: `uq_job_event (tenant_id, job_id, event_type, occurred_at)`; `ck_job_event_type`.

## `laundry.linen_condition_log`

- _DB-10_: `ck_condition_log_quantity (quantity > 0)`; `ck_condition_log_change (from_code <> to_code)`.

## `laundry.linen_exception`

- _DB-10_: `ck_exception_amounts (quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_exception_replacement (exception_type <> 'replacement' OR replacement_linen_type_id IS NOT NULL)`; `ck_exception_resolve (status = 'open' OR resolved_at IS NOT NULL)`; `ck_exception_status`.

## `restaurant.meal_package`

- _DB-07_: `uq_meal_package_code (tenant_id, outlet_id, code)`; `uq_meal_package_tenant_id (tenant_id, id)`; `uq_meal_package_scope_id (tenant_id, property_id, id)`; `ck_meal_package_price (current_price_amount >= 0)`; `ck_meal_package_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_meal_package_status`.

## `restaurant.meal_package_revision`

- _DB-07_: `uq_meal_package_revision (tenant_id, meal_package_id, revision_no)`; `uq_meal_package_revision_tenant_id (tenant_id, id)` for composite FKs; `uq_meal_package_revision_scope_id (tenant_id, property_id, id)`; `ck_meal_package_revision_price (price_amount >= 0)`; `ck_meal_package_revision_dates (effective_to IS NULL OR effective_to >= effective_from)`.

## `restaurant.meal_package_item`

- _DB-07_: `uq_meal_package_item (tenant_id, meal_package_id, menu_item_id)`; `ck_meal_package_item_quantity (quantity > 0)`; `ck_meal_package_item_status`.

## `restaurant.meal_package_revision_item`

- _DB-07_: `uq_package_revision_item (tenant_id, meal_package_revision_id, menu_item_id)`; `ck_package_revision_item (quantity > 0 AND unit_price_snapshot >= 0)`.

## `restaurant.recipe`

- _DB-07_: `uq_recipe_code (tenant_id, property_id, code)`; `uq_recipe_tenant_id (tenant_id, id)`; `ck_recipe_status`.

## `restaurant.recipe_version`

- _DB-07_: `uq_recipe_version (tenant_id, recipe_id, version_no)`; `uq_recipe_version_tenant_id (tenant_id, id)` for composite FKs; `uq_recipe_version_scope_id (tenant_id, property_id, id)`; `ck_recipe_version_yield (yield_quantity > 0)`; `ck_recipe_version_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_recipe_version_status`.

## `restaurant.recipe_version_ingredient`

- _DB-07_: `uq_recipe_version_ingredient (tenant_id, recipe_version_id, inventory_item_id)`; `ck_recipe_ingredient_quantity (quantity > 0 AND unit_cost >= 0 AND waste_factor >= 0)`.

## `restaurant.menu_item_recipe`

- _DB-07_: `uq_menu_item_recipe (tenant_id, menu_item_id, recipe_version_id, effective_from)`; `ck_menu_item_recipe_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_menu_item_recipe_status`.

## `operations.housekeeping_status`

- _DB-13_: primary key `code`; `ck_housekeeping_status_availability ((code IN ('clean','inspected')) = is_available)`.

## `operations.asset_condition`

- _DB-13_: primary key `code`; `ck_asset_condition_operational ((code <> 'out_of_service') = is_operational)`.

## `operations.room_status`

- _DB-13_: `uq_room_status (tenant_id, property_id, accommodation_unit_id)`; `uq_room_status_tenant_id (tenant_id, id)` for composite FKs; `ck_room_status_source`.

## `operations.room_status_log`

- _DB-13_: `ck_room_status_log_change (from_code <> to_code)`.

## `operations.housekeeping_task_type`

- _DB-13_: `uq_housekeeping_task_type_code (tenant_id, code)`; `uq_housekeeping_task_type_tenant_id (tenant_id, id)` for composite FKs; `ck_task_type_duration (default_duration_minutes >= 0)`; `ck_housekeeping_task_type_status`.

## `operations.housekeeping_schedule`

- _DB-13_: `uq_housekeeping_schedule_number (tenant_id, property_id, schedule_number)`; `uq_housekeeping_schedule_tenant_id (tenant_id, id)` for composite FKs; `ck_schedule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_housekeeping_recurrence`; `ck_housekeeping_schedule_status`. Application-enforced invariant: `accommodation_unit_id` and `accommodation_category_id` are mutually exclusive.

## `operations.housekeeping_task`

- _DB-13_: `uq_housekeeping_task_number (tenant_id, property_id, task_number)`; `uq_housekeeping_task_tenant_id (tenant_id, id)` for composite FKs; `uq_housekeeping_task_dedupe (tenant_id, source, source_id, task_type_id) WHERE source_id IS NOT NULL`; `ck_task_times (started_at IS NULL OR due_at IS NULL OR started_at >= due_at - interval '1 day')`; `ck_task_complete (status <> 'completed' OR completed_at IS NOT NULL)`; `ck_housekeeping_task_status`; `ck_task_priority`.

## `operations.room_inspection`

- _DB-13_: `uq_room_inspection_number (tenant_id, property_id, inspection_number)`; `uq_room_inspection_tenant_id (tenant_id, id)` for composite FKs; `ck_inspection_complete (status <> 'completed' OR inspected_at IS NOT NULL)`; `ck_inspection_result`; `ck_room_inspection_status`.

## `operations.room_inspection_item`

- _DB-13_: `uq_room_inspection_item (tenant_id, room_inspection_id, line_no)`; `ck_inspection_item_result`.

## `operations.maintenance_asset_category`

- _DB-13_: `uq_maintenance_asset_category_code (tenant_id, code)`; `uq_maintenance_asset_category_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_category_no_self_parent (parent_category_id <> id)`; `ck_maintenance_asset_category_status`.

## `operations.maintenance_asset`

- _DB-13_: `uq_maintenance_asset_number (tenant_id, asset_number)`; `uq_maintenance_asset_tenant_id (tenant_id, id)` for composite FKs; `uq_maintenance_asset_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_maintenance_asset_status`. Application-enforced invariant: `department_id` requires `property_id`.

## `operations.asset_condition_log`

- _DB-13_: `ck_asset_condition_log_change (from_code <> to_code)`.

## `operations.maintenance_request`

- _DB-13_: `uq_maintenance_request_number (tenant_id, property_id, request_number)`; `uq_maintenance_request_tenant_id (tenant_id, id)` for composite FKs; `uq_maintenance_request_scope_id (tenant_id, property_id, id)` for composite FKs; `uq_maintenance_request_dedupe (tenant_id, source_module, source_id) WHERE source_id IS NOT NULL`; `ck_maintenance_request_status`; `ck_maintenance_request_priority`.

## `operations.work_order`

- _DB-13_: `uq_work_order_number (tenant_id, property_id, work_order_number)`; `uq_work_order_tenant_id (tenant_id, id)` for composite FKs; `uq_work_order_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_work_order_costs (estimated_cost >= 0 AND total_cost >= 0)`; `ck_work_order_dates (started_at IS NULL OR scheduled_at IS NULL OR started_at >= scheduled_at - interval '1 day')`; `ck_work_order_complete (status <> 'completed' OR completed_at IS NOT NULL)`; `ck_work_order_status`; `ck_work_order_priority`. Application-enforced invariant: outsourced repair requires `supplier_id`.

## `operations.work_order_line`

- _DB-13_: `uq_work_order_line (tenant_id, work_order_id, line_no)`; `ck_work_order_line_amounts (line_cost >= 0 AND (labor_hours IS NULL OR labor_hours >= 0) AND (labor_rate IS NULL OR labor_rate >= 0) AND (quantity IS NULL OR quantity >= 0) AND (unit_cost IS NULL OR unit_cost >= 0))`; application-enforced invariant: `part_item_id` requires `quantity` and `unit_cost`.

## `operations.maintenance_schedule`

- _DB-13_: `uq_maintenance_schedule_number (tenant_id, property_id, schedule_number)`; `uq_maintenance_schedule_tenant_id (tenant_id, id)` for composite FKs; `ck_maintenance_schedule_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_maintenance_recurrence`; `ck_maintenance_schedule_status`. Application-enforced invariant: `asset_id` and `accommodation_unit_id` are mutually exclusive.

## `operations.maintenance_schedule_run`

- _DB-13_: `uq_maintenance_schedule_run (tenant_id, maintenance_schedule_id, due_date)`; `ck_schedule_run_generated (status <> 'generated' OR (work_order_id IS NOT NULL AND generated_at IS NOT NULL))`; `ck_maintenance_schedule_run_status`.

## `organization.organization`

- _DB-02_: `uq_organization_code (tenant_id, code)`; `uq_organization_tenant_id (tenant_id, id)` for composite FK support; `ck_organization_no_self_parent (parent_organization_id <> id)`; `ck_organization_type`.

## `organization.organization_setting`

- _DB-02_: `uq_organization_setting (tenant_id, organization_id, key)`.

## `organization.legal_entity`

- _DB-02_: `uq_legal_entity_code (tenant_id, code)`; `uq_legal_entity_registration (tenant_id, registration_number)`; `uq_legal_entity_tenant_id (tenant_id, id)` for composite FKs; `ck_legal_entity_status`.

## `organization.business_registration`

- _DB-02_: `ck_registration_dates (expires_at IS NULL OR issued_at IS NULL OR expires_at >= issued_at)`; `uq_registration (tenant_id, legal_entity_id, registration_type, registration_number)`.

## `property.property`

- _DB-02_: `uq_property_code (tenant_id, code)`; `uq_property_tenant_id (tenant_id, id)` for composite FK support; `ck_property_type`; `ck_property_status`.

## `property.property_legal_entity`

- _DB-02_: `ck_property_legal_dates`; `uq_property_legal_active (tenant_id, property_id, legal_entity_id, effective_from)`; partial unique `uq_property_legal_primary (tenant_id, property_id) WHERE is_primary = true AND effective_to IS NULL`.

## `property.department`

- _DB-02_: `uq_department_code (tenant_id, property_id, code)`; `uq_department_scope_id (tenant_id, property_id, id)`; `ck_department_no_self_parent`.

## `property.property_setting`

- _DB-02_: `uq_property_setting (tenant_id, property_id, key)`.

## `platform.plan`

- _DB-01_: `uq_plan_code (code)`; `ck_plan_billing_interval IN ('monthly','annual')`.

## `platform.module`

- _DB-01_: `uq_module_code (code)`.

## `platform.plan_module`

- _DB-01_: `uq_plan_module (plan_id, module_id)`.

## `platform.platform_admin`

- _DB-01_: `uq_platform_admin_user (user_id)`; `ck_platform_admin_status`.

## `platform.platform_setting`

- _DB-01_: `uq_platform_setting_key (key)`.

## `platform.usage_metric`

- _DB-01_: `uq_usage_metric_code (code)`.

## `tenancy.tenant`

- _DB-01_: `uq_tenant_code (code)`; `ck_tenant_status`; `ck_tenant_currency_code` (three uppercase letters).

## `tenancy.tenant_setting`

- _DB-01_: `uq_tenant_setting (tenant_id, key)`.

## `tenancy.subscription`

- _DB-01_: `uq_subscription_tenant_id (tenant_id, id)` for composite FKs; `ck_subscription_dates (end_date IS NULL OR end_date >= start_date)`; `ck_subscription_status`.

## `tenancy.subscription_property_fee`

- _DB-01_: `ck_property_fee_dates`; `uq_property_fee_active (tenant_id, subscription_id, property_id, effective_from)`.

## `tenancy.subscription_module`

- _DB-01_: `uq_subscription_module (tenant_id, subscription_id, module_id)`; `ck_module_dates (disabled_at IS NULL OR enabled_at IS NULL OR disabled_at >= enabled_at)`.

## `tenancy.subscription_change`

- _DB-01_: `ck_subscription_change_type`.

## `pms.accommodation_category`

- _DB-04_: `uq_accommodation_category_code (tenant_id, property_id, code)`; `uq_category_tenant_id (tenant_id, id)`; `ck_category_capacity`; `ck_category_status`.

## `pms.accommodation_unit`

- _DB-04_: `uq_accommodation_unit_code (tenant_id, property_id, code)`; `uq_unit_tenant_id (tenant_id, id)`; `uq_unit_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_unit_status`.

## `pms.accommodation_unit_attribute`

- _DB-04_: `uq_unit_attribute (tenant_id, accommodation_unit_id, key)`.

## `pms.rate_plan`

- _DB-04_: `uq_rate_plan_code (tenant_id, property_id, code)`; `uq_rate_plan_tenant_id (tenant_id, id)`; `ck_rate_plan_status`.

## `pms.rate_plan_version`

- _DB-04_: `uq_rate_plan_version (tenant_id, rate_plan_id, version_no)`; `uq_rate_plan_version_tenant_id (tenant_id, id)`; `ck_rate_plan_version_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_rate_plan_version_status`.

## `pms.season`

- _DB-04_: `uq_season_code (tenant_id, property_id, code, EXTRACT(YEAR FROM start_date))` — expression unique index; `uq_season_tenant_id (tenant_id, id)`; `ck_season_dates (end_date >= start_date)`; `ck_season_status`.

## `pms.rate`

- _DB-04_: `uq_rate_scope` expression unique index on `(tenant_id, rate_plan_version_id, accommodation_category_id, COALESCE(season_id, '00000000-0000-0000-0000-000000000000'::uuid), min_stay_nights, COALESCE(max_stay_nights, 0))`; `ck_rate_amount (amount >= 0)`; `ck_rate_stay_nights (max_stay_nights IS NULL OR max_stay_nights >= min_stay_nights)`.

## `pms.reservation_status`

- _DB-04_: primary key `code`; `ck_reservation_status_flags ((code IN ('confirmed','checked_in')) = blocks_availability)`.

## `pms.reservation_status_transition`

- _DB-04_: `uq_status_transition (from_code, to_code)`; `ck_status_transition_not_self (from_code <> to_code)`.

## `pms.availability_block`

- _DB-04_: `uq_availability_block (tenant_id, accommodation_unit_id, start_date, end_date, reason)`; `ck_availability_block_dates (end_date > start_date)`; `ck_availability_block_status`.

## `pms.reservation`

- _DB-04_: `uq_reservation_code (tenant_id, code)`; `uq_reservation_tenant_id (tenant_id, id)`; `ck_reservation_dates (check_out_date > check_in_date)`; `ck_reservation_guests (adults >= 1 AND children >= 0)`; `ck_reservation_amounts (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`; `ck_reservation_tentative_expiry (status_code <> 'tentative' OR tentative_expires_at IS NOT NULL)`; `ck_reservation_assignment (status_code NOT IN ('confirmed','checked_in','checked_out') OR accommodation_unit_id IS NOT NULL)`. Application-enforced invariant: `checked_out`, `cancelled` and `no_show` require the corresponding timestamp or cancellation reason.

## `pms.reservation_nightly_rate`

- _DB-04_: `uq_reservation_nightly_rate (tenant_id, reservation_id, stay_date)`; `ck_nightly_rate_amounts (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`.

## `pms.reservation_change`

- _DB-04_: `ck_reservation_change_type`. Application-enforced invariant: `change_type = 'status_changed'` requires both `old_status_code` and `new_status_code`.

## `procurement.supplier`

- _DB-09_: `uq_supplier_code (tenant_id, code)`; `uq_supplier_tenant_id (tenant_id, id)` for composite FKs; `ck_supplier_type`; `ck_supplier_status`; `ck_payment_term_days (payment_term_days >= 0)`.

## `procurement.supplier_contact`

- _DB-09_: `ck_contact_channel (email IS NOT NULL OR phone IS NOT NULL)`; partial unique `uq_supplier_primary_contact (tenant_id, supplier_id) WHERE is_primary = true`.

## `procurement.purchase_request`

- _DB-09_: `uq_purchase_request_number (tenant_id, property_id, request_number)`; `uq_purchase_request_scope_id (tenant_id, property_id, id)`; `ck_purchase_request_status`.

## `procurement.purchase_request_line`

- _DB-09_: `uq_request_line (tenant_id, purchase_request_id, line_no)`; `ck_request_line_amounts (quantity > 0 AND estimated_unit_cost >= 0)`; `ck_request_goods_line (inventory_item_id IS NULL OR uom_id IS NOT NULL)`.

## `procurement.purchase_order`

- _DB-09_: `uq_purchase_order_number (tenant_id, property_id, order_number)`; `uq_purchase_order_tenant_id (tenant_id, id)`; `uq_purchase_order_scope_id (tenant_id, property_id, id)`; `ck_purchase_order_dates (expected_date IS NULL OR expected_date >= order_date)`; `ck_purchase_order_amount (total_amount >= 0)`; `ck_purchase_order_issue (status IN ('draft','pending_approval','cancelled') OR (issued_by IS NOT NULL AND issued_at IS NOT NULL))`; `ck_purchase_order_status`.

## `procurement.purchase_order_line`

- _DB-09_: `uq_purchase_order_line (tenant_id, purchase_order_id, line_no)`; `uq_purchase_order_line_scope_id (tenant_id, property_id, id)`; `ck_po_line_quantities (ordered_quantity > 0 AND received_quantity >= 0 AND returned_quantity >= 0 AND received_quantity <= ordered_quantity)`; `ck_po_line_cost (unit_cost >= 0)`; `ck_po_line_status`.

## `procurement.purchase_approval`

- _DB-09_: `ck_approval_target ((purchase_request_id IS NOT NULL AND purchase_order_id IS NULL) OR (purchase_request_id IS NULL AND purchase_order_id IS NOT NULL))`; `ck_approval_decision (decision <> 'pending' OR decided_at IS NULL)`; partial unique `uq_request_approval_step (tenant_id, purchase_request_id, step_no) WHERE purchase_request_id IS NOT NULL`; partial unique `uq_order_approval_step (tenant_id, purchase_order_id, step_no) WHERE purchase_order_id IS NOT NULL`.

## `procurement.goods_receipt`

- _DB-09_: `uq_goods_receipt_number (tenant_id, property_id, receipt_number)`; `uq_goods_receipt_tenant_id (tenant_id, id)`; `uq_goods_receipt_scope_id (tenant_id, property_id, id)`; `ck_goods_receipt_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_goods_receipt_status`.

## `procurement.goods_receipt_line`

- _DB-09_: `uq_goods_receipt_line (tenant_id, goods_receipt_id, line_no)`; `uq_goods_receipt_line_scope_id (tenant_id, property_id, id)`; `ck_receipt_line_amounts (received_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_receipt_line_status`.

## `procurement.supplier_invoice`

- _DB-09_: `uq_supplier_invoice_number (tenant_id, property_id, supplier_id, invoice_number)`; `uq_supplier_invoice_tenant_id (tenant_id, id)`; `uq_supplier_invoice_scope_id (tenant_id, property_id, id)`; `ck_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_invoice_amounts (total_amount >= 0 AND tax_amount >= 0)`; `ck_invoice_status`.

## `procurement.supplier_invoice_line`

- _DB-09_: `uq_supplier_invoice_line (tenant_id, supplier_invoice_id, line_no)`; `ck_invoice_line_amounts (quantity > 0 AND unit_cost >= 0 AND tax_amount >= 0)`.

## `procurement.supplier_return`

- _DB-09_: `uq_supplier_return_number (tenant_id, property_id, return_number)`; `uq_supplier_return_tenant_id (tenant_id, id)`; `uq_supplier_return_scope_id (tenant_id, property_id, id)`; `ck_supplier_return_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_supplier_return_status`.

## `procurement.supplier_return_line`

- _DB-09_: `uq_supplier_return_line (tenant_id, supplier_return_id, line_no)`; `ck_return_line_amounts (returned_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_return_line_status`.

## `procurement.supplier_statement`

- _DB-09_: `uq_supplier_statement (tenant_id, property_id, supplier_id, statement_number)`; `ck_statement_period (period_end >= period_start AND statement_date >= period_end)`; `ck_statement_amount (total_amount >= 0)`; `ck_statement_status`.

## `procurement.supplier_payment_request`

- _DB-09_: `uq_payment_request_number (tenant_id, property_id, request_number)`; `uq_payment_request_tenant_id (tenant_id, id)`; `ck_payment_request_amount (requested_amount > 0)`; `ck_payment_request_approval (status IN ('draft','submitted','cancelled') OR (approved_by IS NOT NULL AND approved_at IS NOT NULL))`; `ck_payment_request_status`.

## `restaurant.order_status`

- _DB-06_: primary key `code`; `ck_order_status_flags ((code IN ('completed','cancelled','voided')) = is_terminal)`.

## `restaurant.outlet`

- _DB-06_: `uq_outlet_code (tenant_id, property_id, code)`; `uq_outlet_tenant_id (tenant_id, id)`; `uq_outlet_scope_id (tenant_id, property_id, id)`; `ck_outlet_type`; `ck_outlet_status`.

## `restaurant.menu`

- _DB-06_: `uq_menu_code (tenant_id, outlet_id, code, effective_from)`; `uq_menu_tenant_id (tenant_id, id)`; `ck_menu_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_menu_status`.

## `restaurant.menu_section`

- _DB-06_: `uq_menu_section_code (tenant_id, menu_id, code)`; `uq_menu_section_tenant_id (tenant_id, id)`; `ck_menu_section_status`.

## `restaurant.menu_item`

- _DB-06_: `uq_menu_item_code (tenant_id, outlet_id, code)`; `uq_menu_item_tenant_id (tenant_id, id)`; `ck_menu_item_status`.

## `restaurant.menu_item_price`

- _DB-06_: `uq_menu_item_price_scope` expression unique index on `(tenant_id, menu_item_id, COALESCE(menu_id, '00000000-0000-0000-0000-000000000000'::uuid), effective_from)`; `ck_item_price_amount (amount >= 0)`; `ck_item_price_dates (effective_to IS NULL OR effective_to >= effective_from)`.

## `restaurant.menu_section_item`

- _DB-06_: `uq_section_item (tenant_id, menu_section_id, menu_item_id)`; `ck_section_item_status`.

## `restaurant.sales_order`

- _DB-06_: `uq_sales_order_number (tenant_id, outlet_id, order_number)`; `uq_sales_order_tenant_id (tenant_id, id)`; `ck_sales_order_amounts (subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`; `ck_sales_order_completion (status_code <> 'completed' OR completed_at IS NOT NULL)`; `ck_sales_order_cancel (status_code NOT IN ('cancelled','voided') OR cancelled_at IS NOT NULL)`.

## `restaurant.order_line`

- _DB-06_: `uq_order_line_idempotency (tenant_id, sales_order_id, idempotency_key)`; `uq_order_line_no (tenant_id, sales_order_id, line_no)`; `uq_order_line_tenant_id (tenant_id, id)`; `uq_order_line_scope_id (tenant_id, property_id, id)`; `ck_order_line_amounts (quantity > 0 AND unit_price >= 0 AND discount_amount >= 0 AND tax_amount >= 0)`; `ck_order_line_status`.

## `restaurant.order_line_tax`

- _DB-06_: `uq_order_line_tax (tenant_id, order_line_id, tax_code_id, calculation_order)`; `ck_order_line_tax_amount (tax_rate >= 0 AND tax_amount >= 0)`.

## `restaurant.order_discount`

- _DB-06_: `ck_discount_type`; `ck_discount_value ((discount_type = 'percentage' AND rate IS NOT NULL AND rate >= 0) OR (discount_type = 'fixed' AND amount >= 0))`; `ck_discount_amount (amount >= 0)`.

## `restaurant.kitchen_ticket`

- _DB-06_: `uq_kitchen_ticket_number (tenant_id, property_id, ticket_number)`; `uq_kitchen_ticket_tenant_id (tenant_id, id)`; `ck_kitchen_ticket_status`; `ck_kitchen_ticket_dates (completed_at IS NULL OR completed_at >= COALESCE(started_at, printed_at))`.

## `restaurant.kitchen_ticket_line`

- _DB-06_: `uq_ticket_line (tenant_id, kitchen_ticket_id, order_line_id)`; `ck_ticket_line_quantity (quantity > 0 AND prepared_quantity >= 0 AND prepared_quantity <= quantity)`; `ck_ticket_line_status`.

## `restaurant.ingredient_consumption`

- _DB-06_: `ck_ingredient_consumption_quantity (quantity > 0 AND unit_cost >= 0)`; `ck_ingredient_consumption_status`.

## `restaurant.waste_record`

- _DB-06_: `ck_waste_quantity (quantity > 0 AND unit_cost >= 0)`; `ck_waste_reason`.

## `restaurant.payment`

- _DB-06_: `uq_restaurant_payment_idempotency (tenant_id, sales_order_id, idempotency_key)`; `ck_restaurant_payment_amount (amount > 0)`; `ck_folio_payment_method (method <> 'folio_charge' OR folio_payment_id IS NOT NULL)`; `ck_restaurant_payment_status`.

## `restaurant.folio_charge_request`

- _DB-06_: `uq_folio_charge_request (tenant_id, sales_order_id, folio_id, idempotency_key)`; `ck_folio_charge_amount (amount > 0)`; `ck_folio_charge_status`.
