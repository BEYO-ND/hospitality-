# Index Catalog

**Document ID:** DD-02
**Status:** Generated from the logical models. Do not edit by hand; run `python3 scripts/generate-documentation/generate_constraint_index_catalogs.py`.

Every index declared in the logical models, grouped by entity. Primary keys are implied by the PK column in each logical model.

Entities with entries: **200** · Total entries: **200**

## `billing.billing_period`

- _DB-14_: primary key; `ix_billing_period_tenant (tenant_id, year, month)`.

## `billing.usage_rate`

- _DB-14_: primary key; `ix_usage_rate_metric (tenant_id, metric_id, effective_from DESC)`; `ix_usage_rate_property (tenant_id, property_id)`.

## `billing.usage_record`

- _DB-14_: primary key; `ix_usage_record_event (tenant_id, event_id)`; `ix_usage_record_period_metric (tenant_id, billing_period_id, metric_id)`; `ix_usage_record_property (tenant_id, property_id, occurred_at DESC)`.

## `billing.usage_summary`

- _DB-14_: primary key; `ix_usage_summary_period (tenant_id, billing_period_id, status)`; `ix_usage_summary_metric (tenant_id, metric_id, billing_period_id)`; `ix_usage_summary_property (tenant_id, property_id, billing_period_id)`.

## `billing.usage_adjustment`

- _DB-14_: primary key; `ix_usage_adjustment_summary (tenant_id, usage_summary_id)`; `ix_usage_adjustment_line (tenant_id, applied_invoice_line_id)`.

## `billing.saas_tax_rule`

- _DB-14_: primary key; `ix_saas_tax_rule_code (tenant_id, code, effective_from DESC)`.

## `billing.saas_invoice`

- _DB-14_: primary key; `ix_saas_invoice_period (tenant_id, billing_period_id, status)`; `ix_saas_invoice_subscription (tenant_id, subscription_id, issue_date DESC)`; `ix_saas_invoice_status (tenant_id, status, due_date)`.

## `billing.saas_invoice_line`

- _DB-14_: primary key; `ix_saas_invoice_line_invoice (tenant_id, invoice_id, line_no)`; `ix_saas_invoice_line_property (tenant_id, source_property_id)`; `ix_saas_invoice_line_usage (tenant_id, usage_summary_id)`.

## `billing.saas_payment`

- _DB-14_: primary key; `ix_saas_payment_tenant_status (tenant_id, status, paid_at DESC)`; `ix_saas_payment_provider (tenant_id, provider, provider_reference)`.

## `billing.saas_payment_allocation`

- _DB-14_: primary key; `ix_payment_allocation_payment (tenant_id, payment_id)`; `ix_payment_allocation_invoice (tenant_id, invoice_id)`.

## `finance.accounting_book`

- _DB-11_: primary key; `ix_accounting_book_entity (tenant_id, legal_entity_id)`; `ix_accounting_book_code (tenant_id, legal_entity_id, code)`.

## `finance.financial_period`

- _DB-11_: primary key; `ix_financial_period_book (tenant_id, accounting_book_id, year, month)`; `ix_financial_period_status (tenant_id, status)`.

## `finance.account`

- _DB-11_: primary key; `ix_account_parent (tenant_id, parent_account_id)`; `ix_account_code (tenant_id, code)`; `ix_account_type (tenant_id, account_type)`.

## `finance.cost_center`

- _DB-11_: primary key; `ix_cost_center_property (tenant_id, property_id)`; `ix_cost_center_code (tenant_id, code)`.

## `finance.deposit_policy`

- _DB-11_: primary key; `ix_deposit_policy_code (tenant_id, code)`.

## `finance.tax_code`

- _DB-11_: primary key; `ix_tax_code_code (tenant_id, code)`.

## `finance.tax_rule`

- _DB-11_: primary key; `ix_tax_rule_code (tenant_id, tax_code_id, effective_from)`; `ix_tax_rule_effective (tenant_id, effective_from, effective_to)`.

## `finance.tax_component`

- _DB-11_: primary key; `ix_tax_component_rule (tenant_id, tax_rule_id, calculation_order)`; `ix_tax_component_code (tenant_id, component_tax_code_id)`.

## `finance.journal_entry`

- _DB-11_: primary key; `ix_journal_book_date (tenant_id, accounting_book_id, posting_date)`; `ix_journal_period (tenant_id, financial_period_id)`; `ix_journal_source (tenant_id, source_module, source_id)`.

## `finance.journal_line`

- _DB-11_: primary key; `ix_journal_line_entry (tenant_id, journal_entry_id, line_no)`; `ix_journal_line_account (tenant_id, account_id, created_at DESC)`; `ix_journal_line_cost_center (tenant_id, cost_center_id)`.

## `finance.ap_invoice`

- _DB-11_: primary key; `ix_ap_invoice_supplier (tenant_id, supplier_id)`; `ix_ap_invoice_book (tenant_id, accounting_book_id, invoice_date)`; `ix_ap_invoice_status (tenant_id, status)`.

## `finance.ar_invoice`

- _DB-11_: primary key; `ix_ar_invoice_property (tenant_id, property_id, invoice_date)`; `ix_ar_invoice_folio (tenant_id, folio_id)`; `ix_ar_invoice_status (tenant_id, status)`.

## `finance.bank_account`

- _DB-11_: primary key; `ix_bank_account_entity (tenant_id, legal_entity_id)`.

## `finance.payment`

- _DB-11_: primary key; `ix_payment_entity (tenant_id, legal_entity_id, paid_at DESC)`; `ix_payment_supplier (tenant_id, supplier_id)`; `ix_payment_source (tenant_id, source_module, source_id)`.

## `finance.payment_allocation`

- _DB-11_: primary key; `ix_allocation_payment (tenant_id, payment_id)`; `ix_allocation_ap (tenant_id, ap_invoice_id)`; `ix_allocation_ar (tenant_id, ar_invoice_id)`.

## `finance.bank_reconciliation`

- _DB-11_: primary key; `ix_reconciliation_account (tenant_id, bank_account_id, statement_date DESC)`; `ix_reconciliation_period (tenant_id, financial_period_id)`.

## `finance.budget`

- _DB-11_: primary key; `ix_budget_book (tenant_id, accounting_book_id)`; `ix_budget_period (tenant_id, financial_period_id)`.

## `finance.asset_category`

- _DB-11_: primary key; `ix_asset_category_code (tenant_id, code)`.

## `finance.asset`

- _DB-11_: primary key; `ix_asset_category (tenant_id, category_id)`; `ix_asset_property (tenant_id, property_id)`; `ix_asset_book (tenant_id, accounting_book_id)`.

## `finance.asset_depreciation`

- _DB-11_: primary key; `ix_depreciation_asset (tenant_id, asset_id, financial_period_id)`; `ix_depreciation_period (tenant_id, financial_period_id)`.

## `finance.consolidation_group`

- _DB-11_: primary key; `ix_consolidation_group_org (tenant_id, organization_id)`.

## `finance.consolidation_group_member`

- _DB-11_: primary key; `ix_group_member_group (tenant_id, consolidation_group_id)`; `ix_group_member_entity (tenant_id, legal_entity_id)`.

## `finance.intercompany_transaction`

- _DB-11_: primary key; `ix_intercompany_from (tenant_id, from_legal_entity_id, transaction_date)`; `ix_intercompany_to (tenant_id, to_legal_entity_id, transaction_date)`.

## `finance.elimination_entry`

- _DB-11_: primary key; `ix_elimination_group (tenant_id, consolidation_group_id, financial_period_id)`; `ix_elimination_intercompany (tenant_id, intercompany_transaction_id)`.

## `guests.guest_profile`

- _DB-05_: primary key; `ix_guest_profile_tenant (tenant_id, status)`; `ix_guest_profile_email (tenant_id, email)`; `ix_guest_profile_phone (tenant_id, phone)`; `ix_guest_profile_user (tenant_id, user_id)`.

## `guests.reservation_guest`

- _DB-05_: primary key; `ix_reservation_guest_reservation (tenant_id, reservation_id)`; `ix_reservation_guest_profile (tenant_id, guest_profile_id)`.

## `guests.folio`

- _DB-05_: primary key; `ix_folio_property (tenant_id, property_id, opened_at DESC)`; `ix_folio_guest (tenant_id, guest_profile_id)`; `ix_folio_reservation (tenant_id, reservation_id)`; `ix_folio_status (tenant_id, status)`.

## `guests.folio_authorization`

- _DB-05_: primary key; `ix_authorization_folio (tenant_id, folio_id)`; `ix_authorization_guest (tenant_id, guest_profile_id, status)`; `ix_authorization_module (tenant_id, module_code, status)`.

## `guests.folio_line`

- _DB-05_: primary key; `ix_folio_line_folio (tenant_id, folio_id, created_at DESC)`; `ix_folio_line_source (tenant_id, source_module, source_id)`; `ix_folio_line_tax_code (tenant_id, tax_code_id)`.

## `guests.folio_line_tax`

- _DB-05_: primary key; `ix_folio_line_tax_line (tenant_id, folio_line_id, calculation_order)`; `ix_folio_line_tax_code (tenant_id, tax_code_id)`.

## `guests.deposit`

- _DB-05_: primary key; `ix_deposit_property (tenant_id, property_id, received_at DESC)`; `ix_deposit_reservation (tenant_id, reservation_id)`; `ix_deposit_folio (tenant_id, folio_id)`; `ix_deposit_guest (tenant_id, guest_profile_id)`.

## `guests.folio_payment`

- _DB-05_: primary key; `ix_folio_payment_folio (tenant_id, folio_id, paid_at DESC)`; `ix_folio_payment_deposit (tenant_id, deposit_id)`; `ix_folio_payment_status (tenant_id, status)`.

## `guests.payment_allocation`

- _DB-05_: primary key; `ix_allocation_payment (tenant_id, payment_id)`; `ix_allocation_line (tenant_id, folio_line_id)`; `ix_allocation_property (tenant_id, property_id, allocated_at)`.

## `guests.refund`

- _DB-05_: primary key; `ix_refund_folio (tenant_id, folio_id, created_at DESC)`; `ix_refund_status (tenant_id, status)`; `ix_refund_deposit (tenant_id, deposit_id)`; `ix_refund_payment (tenant_id, payment_id)`.

## `hr.employee`

- _DB-12_: primary key; `ix_employee_property (tenant_id, property_id)`; `ix_employee_number (tenant_id, employee_number)`; `ix_employee_status (tenant_id, status)`.

## `hr.position`

- _DB-12_: primary key; `ix_position_code (tenant_id, code)`.

## `hr.employment_contract`

- _DB-12_: primary key; `ix_contract_employee (tenant_id, employee_id, start_date DESC)`; `ix_contract_position (tenant_id, position_id)`.

## `hr.employee_assignment`

- _DB-12_: primary key; `ix_assignment_employee (tenant_id, employee_id, effective_from DESC)`; `ix_assignment_property (tenant_id, property_id, effective_from)`; `ix_assignment_cost_center (tenant_id, cost_center_id)`.

## `hr.shift`

- _DB-12_: primary key; `ix_shift_property (tenant_id, property_id)`; `ix_shift_code (tenant_id, property_id, code)`.

## `hr.shift_assignment`

- _DB-12_: primary key; `ix_shift_assignment_employee (tenant_id, employee_id, effective_from DESC)`; `ix_shift_assignment_shift (tenant_id, property_id, shift_id)`.

## `hr.attendance_record`

- _DB-12_: primary key; `ix_attendance_employee (tenant_id, employee_id, work_date DESC)`; `ix_attendance_property (tenant_id, property_id, work_date)`; `ix_attendance_shift (tenant_id, shift_id, work_date)`.

## `hr.leave_type`

- _DB-12_: primary key; `ix_leave_type_code (tenant_id, code)`.

## `hr.leave_balance`

- _DB-12_: primary key; `ix_leave_balance_employee (tenant_id, employee_id, year)`; `ix_leave_balance_type (tenant_id, leave_type_id, year)`.

## `hr.leave_request`

- _DB-12_: primary key; `ix_leave_request_employee (tenant_id, employee_id, start_date DESC)`; `ix_leave_request_type (tenant_id, leave_type_id, status)`; `ix_leave_request_approval (tenant_id, approval_id)`.

## `hr.leave_transaction`

- _DB-12_: primary key; `ix_leave_transaction_balance (tenant_id, leave_balance_id, transaction_date DESC)`; `ix_leave_transaction_employee (tenant_id, employee_id, year)`; `ix_leave_transaction_request (tenant_id, leave_request_id)`.

## `hr.payroll_component`

- _DB-12_: primary key; `ix_payroll_component_code (tenant_id, code)`.

## `hr.employee_compensation`

- _DB-12_: primary key; `ix_employee_compensation_employee (tenant_id, employee_id, effective_from DESC)`; `ix_employee_compensation_component (tenant_id, payroll_component_id)`.

## `hr.payroll_run`

- _DB-12_: primary key; `ix_payroll_run_entity (tenant_id, legal_entity_id, period_start DESC)`; `ix_payroll_run_period (tenant_id, financial_period_id)`; `ix_payroll_run_status (tenant_id, status, period_start DESC)`.

## `hr.payroll_run_line`

- _DB-12_: primary key; `ix_payroll_line_run (tenant_id, payroll_run_id)`; `ix_payroll_line_employee (tenant_id, employee_id, created_at DESC)`; `ix_payroll_line_cost_center (tenant_id, cost_center_id)`.

## `hr.payroll_line_detail`

- _DB-12_: primary key; `ix_payroll_detail_line (tenant_id, payroll_run_line_id)`; `ix_payroll_detail_component (tenant_id, payroll_component_id)`.

## `hr.expense_category`

- _DB-12_: primary key; `ix_expense_category_code (tenant_id, code)`.

## `hr.employee_expense`

- _DB-12_: primary key; `ix_expense_employee (tenant_id, employee_id, created_at DESC)`; `ix_expense_property (tenant_id, property_id, status)`; `ix_expense_payment (tenant_id, payment_id)`.

## `hr.employee_expense_line`

- _DB-12_: primary key; `ix_expense_line_expense (tenant_id, expense_id, line_no)`; `ix_expense_line_category (tenant_id, expense_category_id)`; `ix_expense_line_tax_code (tenant_id, tax_code_id)`.

## `identity.user`

- _DB-03_: primary key; `ix_user_status (status)`.

## `identity.user_credential`

- _DB-03_: primary key; unique `(user_id)` covers lookup.

## `identity.password_reset_token`

- _DB-03_: primary key; `ix_password_reset_user (user_id, created_at DESC)`.

## `identity.tenant_membership`

- _DB-03_: primary key; `ix_membership_user (user_id)`; `ix_membership_tenant_status (tenant_id, status)`.

## `identity.role`

- _DB-03_: primary key; `ix_role_tenant (tenant_id, status)`; `ix_role_code (tenant_id, code)`.

## `identity.permission`

- _DB-03_: primary key; `ix_permission_module (module_code)`.

## `identity.role_permission`

- _DB-03_: primary key; `ix_role_permission_role (tenant_id, role_id)`; `ix_role_permission_permission (tenant_id, permission_id)`.

## `identity.tenant_membership_role`

- _DB-03_: primary key; `ix_membership_role_membership (tenant_id, membership_id)`; `ix_membership_role_role (tenant_id, role_id)`.

## `identity.tenant_invitation`

- _DB-03_: primary key; `ix_invitation_tenant_status (tenant_id, status, created_at DESC)`; `ix_invitation_email (email)`.

## `identity.scoped_role_assignment`

- _DB-03_: primary key; `ix_scoped_role_membership (tenant_id, membership_id)`; `ix_scoped_role_property (tenant_id, property_id)`; `ix_scoped_role_department (tenant_id, property_id, department_id)`.

## `identity.user_session`

- _DB-03_: primary key; `ix_session_membership (tenant_id, membership_id)`; `ix_session_user (tenant_id, user_id)`; `ix_session_expiry (expires_at)`.

## `identity.sensitive_action_approval`

- _DB-03_: primary key; `ix_approval_tenant_status (tenant_id, status, requested_at DESC)`; `ix_approval_resource (tenant_id, resource_type, resource_id)`.

## `integrations.outbox_event`

- _DB-15_: primary key; `ix_outbox_event_tenant (tenant_id)`; `ix_outbox_event_status (tenant_id, status)`; `ix_outbox_event_property (tenant_id, property_id)`; `ix_outbox_event_attempts (tenant_id, attempts)`.

## `integrations.outbox_dead_letter`

- _DB-15_: primary key; `ix_outbox_dead_letter_event (tenant_id, event_id)`.

## `integrations.integration_connection`

- _DB-15_: primary key; `ix_integration_connection_tenant (tenant_id, provider)`.

## `integrations.webhook_endpoint`

- _DB-15_: primary key; `ix_webhook_endpoint_connection (tenant_id, integration_connection_id)`; `ix_webhook_endpoint_active (tenant_id, is_active)`.

## `integrations.webhook_delivery`

- _DB-15_: primary key; `ix_webhook_delivery_event (tenant_id, event_id)`; `ix_webhook_delivery_endpoint (tenant_id, endpoint_id)`.

## `integrations.integration_log`

- _DB-15_: primary key; `ix_integration_log_connection (tenant_id, integration_connection_id)`.

## `integrations.background_job`

- _DB-15_: primary key; `ix_background_job_tenant (tenant_id, status)`.

## `notifications.notification_template`

- _DB-15_: primary key; `ix_notification_template_code (tenant_id, code)`.

## `notifications.notification`

- _DB-15_: primary key; `ix_notification_template (tenant_id, template_id)`; `ix_notification_event (tenant_id, event_id)`.

## `notifications.notification_delivery`

- _DB-15_: primary key; `ix_notification_delivery_notification (tenant_id, notification_id)`.

## `audit.platform_audit_log`

- _DB-15_: primary key; `ix_platform_audit_log_tenant (tenant_id)`; `ix_platform_audit_log_actor (actor_id)`.

## `inventory.category`

- _DB-08_: primary key; `ix_category_parent (tenant_id, parent_category_id)`; `ix_category_code (tenant_id, code)`.

## `inventory.uom`

- _DB-08_: primary key; `ix_uom_code (tenant_id, code)`; `ix_uom_dimension (tenant_id, dimension)`.

## `inventory.uom_conversion`

- _DB-08_: primary key; `ix_uom_conversion_from (tenant_id, from_uom_id)`; `ix_uom_conversion_to (tenant_id, to_uom_id)`.

## `inventory.item`

- _DB-08_: primary key; `ix_item_category (tenant_id, category_id)`; `ix_item_property (tenant_id, property_id)`; `ix_item_code (tenant_id, code)`.

## `inventory.warehouse`

- _DB-08_: primary key; `ix_warehouse_property (tenant_id, property_id)`; `ix_warehouse_code (tenant_id, property_id, code)`.

## `inventory.location`

- _DB-08_: primary key; `ix_location_warehouse (tenant_id, warehouse_id)`; `ix_location_code (tenant_id, warehouse_id, code)`.

## `inventory.batch`

- _DB-08_: primary key; `ix_batch_item (tenant_id, item_id)`; `ix_batch_expiry (tenant_id, expiry_date)`; `ix_batch_supplier (tenant_id, supplier_id)`.

## `inventory.stock_movement`

- _DB-08_: primary key; `ix_movement_item_date (tenant_id, item_id, movement_date DESC)`; `ix_movement_warehouse_date (tenant_id, warehouse_id, movement_date DESC)`; `ix_movement_batch (tenant_id, batch_id)`; `ix_movement_source (tenant_id, source_module, source_id)`; `ix_movement_transfer (tenant_id, transfer_group_id)`.

## `inventory.stock_balance`

- _DB-08_: primary key; `ix_balance_item (tenant_id, item_id)`; `ix_balance_warehouse (tenant_id, warehouse_id)`; `ix_balance_batch (tenant_id, batch_id)`.

## `inventory.cost_layer`

- _DB-08_: primary key; `ix_cost_layer_item (tenant_id, item_id, received_at)`; `ix_cost_layer_warehouse (tenant_id, warehouse_id)`; `ix_cost_layer_status (tenant_id, status)`.

## `inventory.stock_count`

- _DB-08_: primary key; `ix_stock_count_warehouse (tenant_id, warehouse_id, counted_at DESC)`; `ix_stock_count_status (tenant_id, status)`.

## `inventory.stock_count_line`

- _DB-08_: primary key; `ix_count_line_count (tenant_id, stock_count_id)`; `ix_count_line_item (tenant_id, item_id)`; `ix_count_line_variance (tenant_id, variance_quantity)`.

## `inventory.reorder_rule`

- _DB-08_: primary key; `ix_reorder_item (tenant_id, item_id, status)`; `ix_reorder_warehouse (tenant_id, warehouse_id)`; `ix_reorder_property (tenant_id, property_id)`.

## `laundry.linen_condition`

- _DB-10_: primary key.

## `laundry.linen_condition_transition`

- _DB-10_: primary key; `ix_linen_transition_from (from_code, to_code)`.

## `laundry.linen_type`

- _DB-10_: primary key; `ix_linen_type_item (tenant_id, inventory_item_id)`; `ix_linen_type_code (tenant_id, code)`.

## `laundry.linen_batch`

- _DB-10_: primary key; `ix_linen_batch_type (tenant_id, linen_type_id)`; `ix_linen_batch_condition (tenant_id, condition_code)`; `ix_linen_batch_property (tenant_id, property_id)`.

## `laundry.provider`

- _DB-10_: primary key; `ix_provider_supplier (tenant_id, supplier_id)`; `ix_provider_code (tenant_id, code)`.

## `laundry.provider_price`

- _DB-10_: primary key; `ix_provider_price_provider (tenant_id, provider_id)`; `ix_provider_price_effective (tenant_id, effective_from, effective_to)`.

## `laundry.job`

- _DB-10_: primary key; `ix_laundry_job_property (tenant_id, property_id)`; `ix_laundry_job_provider (tenant_id, provider_id)`; `ix_laundry_job_status (tenant_id, status, created_at DESC)`.

## `laundry.job_line`

- _DB-10_: primary key; `ix_job_line_job (tenant_id, job_id)`; `ix_job_line_batch (tenant_id, linen_batch_id)`; `ix_job_line_movement (tenant_id, stock_movement_id)`.

## `laundry.job_event`

- _DB-10_: primary key; `ix_job_event_job (tenant_id, job_id, occurred_at DESC)`.

## `laundry.linen_condition_log`

- _DB-10_: primary key; `ix_condition_log_batch (tenant_id, linen_batch_id, changed_at DESC)`; `ix_condition_log_line (tenant_id, job_line_id)`; `ix_condition_log_transition (tenant_id, from_code, to_code)`.

## `laundry.linen_exception`

- _DB-10_: primary key; `ix_exception_batch (tenant_id, linen_batch_id)`; `ix_exception_type (tenant_id, exception_type, created_at DESC)`; `ix_exception_movement (tenant_id, stock_movement_id)`.

## `restaurant.meal_package`

- _DB-07_: primary key; `ix_meal_package_outlet (tenant_id, outlet_id)`; `ix_meal_package_code (tenant_id, outlet_id, code)`; `ix_meal_package_effective (tenant_id, effective_from, effective_to)`.

## `restaurant.meal_package_revision`

- _DB-07_: primary key; `ix_package_revision_package (tenant_id, meal_package_id, revision_no)`; `ix_package_revision_changed (tenant_id, changed_at DESC)`.

## `restaurant.meal_package_item`

- _DB-07_: primary key; `ix_package_item_package (tenant_id, meal_package_id, sort_order)`; `ix_package_item_menu_item (tenant_id, menu_item_id)`.

## `restaurant.meal_package_revision_item`

- _DB-07_: primary key; `ix_package_revision_item_revision (tenant_id, meal_package_revision_id, sort_order)`; `ix_package_revision_item_menu_item (tenant_id, menu_item_id)`.

## `restaurant.recipe`

- _DB-07_: primary key; `ix_recipe_property (tenant_id, property_id)`; `ix_recipe_outlet (tenant_id, outlet_id)`; `ix_recipe_code (tenant_id, property_id, code)`.

## `restaurant.recipe_version`

- _DB-07_: primary key; `ix_recipe_version_recipe (tenant_id, recipe_id, version_no)`; `ix_recipe_version_effective (tenant_id, property_id, effective_from, effective_to)`.

## `restaurant.recipe_version_ingredient`

- _DB-07_: primary key; `ix_recipe_ingredient_version (tenant_id, recipe_version_id, sort_order)`; `ix_recipe_ingredient_item (tenant_id, inventory_item_id)`.

## `restaurant.menu_item_recipe`

- _DB-07_: primary key; `ix_menu_item_recipe_item (tenant_id, menu_item_id, effective_from)`; `ix_menu_item_recipe_version (tenant_id, recipe_version_id)`.

## `operations.housekeeping_status`

- _DB-13_: primary key.

## `operations.asset_condition`

- _DB-13_: primary key.

## `operations.room_status`

- _DB-13_: primary key; `ix_room_status_property (tenant_id, property_id, status_code)`; `ix_room_status_unit (tenant_id, accommodation_unit_id)`.

## `operations.room_status_log`

- _DB-13_: primary key; `ix_room_status_log_unit (tenant_id, accommodation_unit_id, occurred_at DESC)`; `ix_room_status_log_status (tenant_id, room_status_id, occurred_at DESC)`.

## `operations.housekeeping_task_type`

- _DB-13_: primary key; `ix_housekeeping_task_type_code (tenant_id, code)`.

## `operations.housekeeping_schedule`

- _DB-13_: primary key; `ix_housekeeping_schedule_property (tenant_id, property_id, effective_from)`; `ix_housekeeping_schedule_unit (tenant_id, accommodation_unit_id)`; `ix_housekeeping_schedule_type (tenant_id, task_type_id)`.

## `operations.housekeeping_task`

- _DB-13_: primary key; `ix_housekeeping_task_property (tenant_id, property_id, status, due_at)`; `ix_housekeeping_task_unit (tenant_id, accommodation_unit_id, created_at DESC)`; `ix_housekeeping_task_assignee (tenant_id, assigned_to_employee_id, due_at)`.

## `operations.room_inspection`

- _DB-13_: primary key; `ix_room_inspection_unit (tenant_id, accommodation_unit_id, inspected_at DESC)`; `ix_room_inspection_task (tenant_id, housekeeping_task_id)`.

## `operations.room_inspection_item`

- _DB-13_: primary key; `ix_inspection_item_inspection (tenant_id, room_inspection_id, line_no)`.

## `operations.maintenance_asset_category`

- _DB-13_: primary key; `ix_maintenance_asset_category_parent (tenant_id, parent_category_id)`; `ix_maintenance_asset_category_code (tenant_id, code)`.

## `operations.maintenance_asset`

- _DB-13_: primary key; `ix_maintenance_asset_property (tenant_id, property_id, status)`; `ix_maintenance_asset_category (tenant_id, category_id)`; `ix_maintenance_asset_finance (tenant_id, finance_asset_id)`.

## `operations.asset_condition_log`

- _DB-13_: primary key; `ix_asset_condition_log_asset (tenant_id, asset_id, occurred_at DESC)`; `ix_asset_condition_log_property (tenant_id, property_id, occurred_at DESC)`.

## `operations.maintenance_request`

- _DB-13_: primary key; `ix_maintenance_request_property (tenant_id, property_id, status, requested_at DESC)`; `ix_maintenance_request_asset (tenant_id, asset_id)`; `ix_maintenance_request_unit (tenant_id, accommodation_unit_id)`.

## `operations.work_order`

- _DB-13_: primary key; `ix_work_order_property (tenant_id, property_id, status, scheduled_at)`; `ix_work_order_request (tenant_id, maintenance_request_id)`; `ix_work_order_asset (tenant_id, asset_id, completed_at DESC)`; `ix_work_order_supplier (tenant_id, supplier_id)`.

## `operations.work_order_line`

- _DB-13_: primary key; `ix_work_order_line_work_order (tenant_id, work_order_id, line_no)`; `ix_work_order_line_item (tenant_id, part_item_id)`; `ix_work_order_line_movement (tenant_id, stock_movement_id)`.

## `operations.maintenance_schedule`

- _DB-13_: primary key; `ix_maintenance_schedule_property (tenant_id, property_id, status, next_due_date)`; `ix_maintenance_schedule_asset (tenant_id, asset_id)`; `ix_maintenance_schedule_unit (tenant_id, accommodation_unit_id)`.

## `operations.maintenance_schedule_run`

- _DB-13_: primary key; `ix_schedule_run_schedule (tenant_id, maintenance_schedule_id, due_date)`; `ix_schedule_run_work_order (tenant_id, work_order_id)`.

## `organization.organization`

- _DB-02_: primary key; `ix_organization_parent (tenant_id, parent_organization_id)`; `ix_organization_code (tenant_id, code)`.

## `organization.organization_setting`

- _DB-02_: primary key; `ix_organization_setting_org (tenant_id, organization_id)`.

## `organization.legal_entity`

- _DB-02_: primary key; `ix_legal_entity_org (tenant_id, organization_id)`.

## `organization.business_registration`

- _DB-02_: primary key; `ix_registration_entity (tenant_id, legal_entity_id)`; `ix_registration_expiry (tenant_id, expires_at)`.

## `property.property`

- _DB-02_: primary key; `ix_property_org (tenant_id, organization_id)`; `ix_property_code (tenant_id, code)`.

## `property.property_legal_entity`

- _DB-02_: primary key; `ix_property_legal_property (tenant_id, property_id)`; `ix_property_legal_entity (tenant_id, legal_entity_id)`.

## `property.department`

- _DB-02_: primary key; `ix_department_property (tenant_id, property_id)`; `ix_department_parent (tenant_id, property_id, parent_department_id)`.

## `property.property_setting`

- _DB-02_: primary key; `ix_property_setting_property (tenant_id, property_id)`.

## `platform.plan`

- _DB-01_: primary key; `ix_plan_is_active (is_active)`.

## `platform.module`

- _DB-01_: primary key.

## `platform.plan_module`

- _DB-01_: primary key; `ix_plan_module_module (module_id)`.

## `platform.platform_admin`

- _DB-01_: primary key.

## `platform.platform_setting`

- _DB-01_: primary key.

## `platform.usage_metric`

- _DB-01_: primary key; `ix_usage_metric_event_type (event_type)`.

## `tenancy.tenant`

- _DB-01_: primary key; `ix_tenant_region (region_code)`.

## `tenancy.tenant_setting`

- _DB-01_: primary key; `ix_tenant_setting_tenant (tenant_id)`.

## `tenancy.subscription`

- _DB-01_: primary key; partial unique `uq_subscription_active (tenant_id) WHERE status IN ('trial','active')`; `ix_subscription_plan (plan_id)`.

## `tenancy.subscription_property_fee`

- _DB-01_: primary key; `ix_property_fee_subscription (tenant_id, subscription_id)`; `ix_property_fee_property (tenant_id, property_id)`.

## `tenancy.subscription_module`

- _DB-01_: primary key; `ix_subscription_module_subscription (tenant_id, subscription_id)`.

## `tenancy.subscription_change`

- _DB-01_: primary key; `ix_subscription_change_subscription (tenant_id, subscription_id, effective_at)`.

## `pms.accommodation_category`

- _DB-04_: primary key; `ix_category_property (tenant_id, property_id)`; `ix_category_code (tenant_id, property_id, code)`.

## `pms.accommodation_unit`

- _DB-04_: primary key; `ix_unit_property (tenant_id, property_id)`; `ix_unit_category (tenant_id, accommodation_category_id)`; `ix_unit_code (tenant_id, property_id, code)`.

## `pms.accommodation_unit_attribute`

- _DB-04_: primary key; `ix_unit_attribute_unit (tenant_id, accommodation_unit_id)`; GIN index on `value` for JSON queries.

## `pms.rate_plan`

- _DB-04_: primary key; `ix_rate_plan_property (tenant_id, property_id)`; `ix_rate_plan_code (tenant_id, property_id, code)`.

## `pms.rate_plan_version`

- _DB-04_: primary key; `ix_rate_plan_version_plan (tenant_id, rate_plan_id)`; `ix_rate_plan_version_effective (tenant_id, property_id, effective_from, effective_to)`.

## `pms.season`

- _DB-04_: primary key; `ix_season_property_dates (tenant_id, property_id, start_date, end_date)`; `ix_season_code (tenant_id, property_id, code)`.

## `pms.rate`

- _DB-04_: primary key; `ix_rate_version (tenant_id, rate_plan_version_id)`; `ix_rate_category (tenant_id, accommodation_category_id)`; `ix_rate_season (tenant_id, season_id)`.

## `pms.reservation_status`

- _DB-04_: primary key.

## `pms.reservation_status_transition`

- _DB-04_: primary key; `ix_status_transition_from (from_code, to_code)`.

## `pms.availability_block`

- _DB-04_: primary key; `ix_availability_block_unit_dates (tenant_id, accommodation_unit_id, start_date, end_date)`; `ix_availability_block_property_dates (tenant_id, property_id, start_date, end_date)`.

## `pms.reservation`

- _DB-04_: primary key; `ix_reservation_property (tenant_id, property_id, check_in_date)`; `ix_reservation_guest (tenant_id, guest_profile_id)`; `ix_reservation_status (tenant_id, status_code, check_in_date)`; `ix_reservation_tenant_unit_start (tenant_id, accommodation_unit_id, check_in_date, check_out_date)`; partial GiST exclusion constraint `ex_reservation_no_overlap` on `(tenant_id, accommodation_unit_id, daterange(check_in_date, check_out_date, '[)') WITH &&) WHERE status_code IN ('confirmed','checked_in') AND accommodation_unit_id IS NOT NULL` (requires `btree_gist`).

## `pms.reservation_nightly_rate`

- _DB-04_: primary key; `ix_nightly_rate_reservation (tenant_id, reservation_id, stay_date)`; `ix_nightly_rate_date (tenant_id, property_id, stay_date)`.

## `pms.reservation_change`

- _DB-04_: primary key; `ix_reservation_change_reservation (tenant_id, reservation_id, changed_at DESC)`; `ix_reservation_change_property (tenant_id, property_id, change_type, changed_at)`.

## `procurement.supplier`

- _DB-09_: primary key; `ix_supplier_code (tenant_id, code)`; `ix_supplier_status (tenant_id, status)`.

## `procurement.supplier_contact`

- _DB-09_: primary key; `ix_supplier_contact_supplier (tenant_id, supplier_id)`.

## `procurement.purchase_request`

- _DB-09_: primary key; `ix_purchase_request_property (tenant_id, property_id)`; `ix_purchase_request_department (tenant_id, department_id)`; `ix_purchase_request_status (tenant_id, status)`.

## `procurement.purchase_request_line`

- _DB-09_: primary key; `ix_request_line_request (tenant_id, purchase_request_id)`; `ix_request_line_item (tenant_id, inventory_item_id)`.

## `procurement.purchase_order`

- _DB-09_: primary key; `ix_purchase_order_property (tenant_id, property_id)`; `ix_purchase_order_supplier (tenant_id, supplier_id)`; `ix_purchase_order_request (tenant_id, purchase_request_id)`; `ix_purchase_order_status (tenant_id, status)`.

## `procurement.purchase_order_line`

- _DB-09_: primary key; `ix_po_line_order (tenant_id, purchase_order_id)`; `ix_po_line_item (tenant_id, inventory_item_id)`.

## `procurement.purchase_approval`

- _DB-09_: primary key; `ix_approval_request (tenant_id, purchase_request_id)`; `ix_approval_order (tenant_id, purchase_order_id)`; `ix_approval_approver (tenant_id, approver_id)`.

## `procurement.goods_receipt`

- _DB-09_: primary key; `ix_goods_receipt_property (tenant_id, property_id)`; `ix_goods_receipt_order (tenant_id, purchase_order_id)`; `ix_goods_receipt_supplier (tenant_id, supplier_id)`.

## `procurement.goods_receipt_line`

- _DB-09_: primary key; `ix_receipt_line_receipt (tenant_id, goods_receipt_id)`; `ix_receipt_line_order_line (tenant_id, purchase_order_line_id)`; `ix_receipt_line_movement (tenant_id, stock_movement_id)`.

## `procurement.supplier_invoice`

- _DB-09_: primary key; `ix_supplier_invoice_property (tenant_id, property_id)`; `ix_supplier_invoice_supplier (tenant_id, supplier_id)`; `ix_supplier_invoice_order (tenant_id, purchase_order_id)`.

## `procurement.supplier_invoice_line`

- _DB-09_: primary key; `ix_invoice_line_invoice (tenant_id, supplier_invoice_id)`; `ix_invoice_line_order_line (tenant_id, purchase_order_line_id)`; `ix_invoice_line_receipt_line (tenant_id, goods_receipt_line_id)`.

## `procurement.supplier_return`

- _DB-09_: primary key; `ix_supplier_return_property (tenant_id, property_id)`; `ix_supplier_return_supplier (tenant_id, supplier_id)`.

## `procurement.supplier_return_line`

- _DB-09_: primary key; `ix_return_line_return (tenant_id, supplier_return_id)`; `ix_return_line_receipt_line (tenant_id, goods_receipt_line_id)`; `ix_return_line_movement (tenant_id, stock_movement_id)`.

## `procurement.supplier_statement`

- _DB-09_: primary key; `ix_statement_supplier (tenant_id, supplier_id)`; `ix_statement_period (tenant_id, period_start, period_end)`.

## `procurement.supplier_payment_request`

- _DB-09_: primary key; `ix_payment_request_property (tenant_id, property_id)`; `ix_payment_request_supplier (tenant_id, supplier_id)`; `ix_payment_request_invoice (tenant_id, supplier_invoice_id)`.

## `restaurant.order_status`

- _DB-06_: primary key.

## `restaurant.outlet`

- _DB-06_: primary key; `ix_outlet_property (tenant_id, property_id)`; `ix_outlet_code (tenant_id, property_id, code)`; `ix_outlet_department (tenant_id, department_id)`.

## `restaurant.menu`

- _DB-06_: primary key; `ix_menu_outlet (tenant_id, outlet_id)`; `ix_menu_effective (tenant_id, property_id, effective_from, effective_to)`.

## `restaurant.menu_section`

- _DB-06_: primary key; `ix_menu_section_menu (tenant_id, menu_id, sort_order)`.

## `restaurant.menu_item`

- _DB-06_: primary key; `ix_menu_item_outlet (tenant_id, outlet_id)`; `ix_menu_item_inventory (tenant_id, inventory_item_id)`; `ix_menu_item_tax_code (tenant_id, tax_code_id)`.

## `restaurant.menu_item_price`

- _DB-06_: primary key; `ix_item_price_item (tenant_id, menu_item_id, effective_from)`; `ix_item_price_menu (tenant_id, menu_id)`.

## `restaurant.menu_section_item`

- _DB-06_: primary key; `ix_section_item_section (tenant_id, menu_section_id, sort_order)`; `ix_section_item_item (tenant_id, menu_item_id)`.

## `restaurant.sales_order`

- _DB-06_: primary key; `ix_sales_order_outlet (tenant_id, outlet_id, ordered_at DESC)`; `ix_sales_order_guest (tenant_id, guest_profile_id)`; `ix_sales_order_folio (tenant_id, folio_id)`; `ix_sales_order_status (tenant_id, status_code, ordered_at)`.

## `restaurant.order_line`

- _DB-06_: primary key; `ix_order_line_order (tenant_id, sales_order_id, line_no)`; `ix_order_line_item (tenant_id, menu_item_id)`; `ix_order_line_package (tenant_id, meal_package_revision_id)`; `ix_order_line_recipe (tenant_id, recipe_version_id)`.

## `restaurant.order_line_tax`

- _DB-06_: primary key; `ix_order_line_tax_line (tenant_id, order_line_id, calculation_order)`; `ix_order_line_tax_code (tenant_id, tax_code_id)`.

## `restaurant.order_discount`

- _DB-06_: primary key; `ix_order_discount_order (tenant_id, sales_order_id)`; `ix_order_discount_line (tenant_id, order_line_id)`; `ix_order_discount_code (tenant_id, code)`.

## `restaurant.kitchen_ticket`

- _DB-06_: primary key; `ix_kitchen_ticket_order (tenant_id, sales_order_id)`; `ix_kitchen_ticket_station_status (tenant_id, station, status, created_at)`.

## `restaurant.kitchen_ticket_line`

- _DB-06_: primary key; `ix_ticket_line_ticket (tenant_id, kitchen_ticket_id, status)`; `ix_ticket_line_order_line (tenant_id, order_line_id)`.

## `restaurant.ingredient_consumption`

- _DB-06_: primary key; `ix_ingredient_consumption_order_line (tenant_id, order_line_id)`; `ix_ingredient_consumption_item (tenant_id, inventory_item_id)`; `ix_ingredient_consumption_movement (tenant_id, stock_movement_id)`.

## `restaurant.waste_record`

- _DB-06_: primary key; `ix_waste_outlet (tenant_id, outlet_id, occurred_at DESC)`; `ix_waste_item (tenant_id, inventory_item_id)`; `ix_waste_reason (tenant_id, reason, occurred_at)`.

## `restaurant.payment`

- _DB-06_: primary key; `ix_restaurant_payment_order (tenant_id, sales_order_id, paid_at DESC)`; `ix_restaurant_payment_folio (tenant_id, folio_payment_id)`; `ix_restaurant_payment_status (tenant_id, status)`.

## `restaurant.folio_charge_request`

- _DB-06_: primary key; `ix_folio_charge_order (tenant_id, sales_order_id)`; `ix_folio_charge_folio (tenant_id, folio_id)`; `ix_folio_charge_status (tenant_id, status, created_at)`.
