# Data Dictionary Index

**Document ID:** DD-00
**Status:** Generated from the logical models. Do not edit by hand; run `python3 scripts/generate-documentation/generate_data_dictionary.py`.

Entities: **200**

## `audit`

- [`audit.platform_audit_log`](audit.platform_audit_log.md)

## `billing`

- [`billing.billing_period`](billing.billing_period.md)
- [`billing.saas_invoice`](billing.saas_invoice.md)
- [`billing.saas_invoice_line`](billing.saas_invoice_line.md)
- [`billing.saas_payment`](billing.saas_payment.md)
- [`billing.saas_payment_allocation`](billing.saas_payment_allocation.md)
- [`billing.saas_tax_rule`](billing.saas_tax_rule.md)
- [`billing.usage_adjustment`](billing.usage_adjustment.md)
- [`billing.usage_rate`](billing.usage_rate.md)
- [`billing.usage_record`](billing.usage_record.md)
- [`billing.usage_summary`](billing.usage_summary.md)

## `finance`

- [`finance.account`](finance.account.md)
- [`finance.accounting_book`](finance.accounting_book.md)
- [`finance.ap_invoice`](finance.ap_invoice.md)
- [`finance.ar_invoice`](finance.ar_invoice.md)
- [`finance.asset`](finance.asset.md)
- [`finance.asset_category`](finance.asset_category.md)
- [`finance.asset_depreciation`](finance.asset_depreciation.md)
- [`finance.bank_account`](finance.bank_account.md)
- [`finance.bank_reconciliation`](finance.bank_reconciliation.md)
- [`finance.budget`](finance.budget.md)
- [`finance.consolidation_group`](finance.consolidation_group.md)
- [`finance.consolidation_group_member`](finance.consolidation_group_member.md)
- [`finance.cost_center`](finance.cost_center.md)
- [`finance.deposit_policy`](finance.deposit_policy.md)
- [`finance.elimination_entry`](finance.elimination_entry.md)
- [`finance.financial_period`](finance.financial_period.md)
- [`finance.intercompany_transaction`](finance.intercompany_transaction.md)
- [`finance.journal_entry`](finance.journal_entry.md)
- [`finance.journal_line`](finance.journal_line.md)
- [`finance.payment`](finance.payment.md)
- [`finance.payment_allocation`](finance.payment_allocation.md)
- [`finance.tax_code`](finance.tax_code.md)
- [`finance.tax_component`](finance.tax_component.md)
- [`finance.tax_rule`](finance.tax_rule.md)

## `guests`

- [`guests.deposit`](guests.deposit.md)
- [`guests.folio`](guests.folio.md)
- [`guests.folio_authorization`](guests.folio_authorization.md)
- [`guests.folio_line`](guests.folio_line.md)
- [`guests.folio_line_tax`](guests.folio_line_tax.md)
- [`guests.folio_payment`](guests.folio_payment.md)
- [`guests.guest_profile`](guests.guest_profile.md)
- [`guests.payment_allocation`](guests.payment_allocation.md)
- [`guests.refund`](guests.refund.md)
- [`guests.reservation_guest`](guests.reservation_guest.md)

## `hr`

- [`hr.attendance_record`](hr.attendance_record.md)
- [`hr.employee`](hr.employee.md)
- [`hr.employee_assignment`](hr.employee_assignment.md)
- [`hr.employee_compensation`](hr.employee_compensation.md)
- [`hr.employee_expense`](hr.employee_expense.md)
- [`hr.employee_expense_line`](hr.employee_expense_line.md)
- [`hr.employment_contract`](hr.employment_contract.md)
- [`hr.expense_category`](hr.expense_category.md)
- [`hr.leave_balance`](hr.leave_balance.md)
- [`hr.leave_request`](hr.leave_request.md)
- [`hr.leave_transaction`](hr.leave_transaction.md)
- [`hr.leave_type`](hr.leave_type.md)
- [`hr.payroll_component`](hr.payroll_component.md)
- [`hr.payroll_line_detail`](hr.payroll_line_detail.md)
- [`hr.payroll_run`](hr.payroll_run.md)
- [`hr.payroll_run_line`](hr.payroll_run_line.md)
- [`hr.position`](hr.position.md)
- [`hr.shift`](hr.shift.md)
- [`hr.shift_assignment`](hr.shift_assignment.md)

## `identity`

- [`identity.password_reset_token`](identity.password_reset_token.md)
- [`identity.permission`](identity.permission.md)
- [`identity.role`](identity.role.md)
- [`identity.role_permission`](identity.role_permission.md)
- [`identity.scoped_role_assignment`](identity.scoped_role_assignment.md)
- [`identity.sensitive_action_approval`](identity.sensitive_action_approval.md)
- [`identity.tenant_invitation`](identity.tenant_invitation.md)
- [`identity.tenant_membership`](identity.tenant_membership.md)
- [`identity.tenant_membership_role`](identity.tenant_membership_role.md)
- [`identity.user`](identity.user.md)
- [`identity.user_credential`](identity.user_credential.md)
- [`identity.user_session`](identity.user_session.md)

## `integrations`

- [`integrations.background_job`](integrations.background_job.md)
- [`integrations.integration_connection`](integrations.integration_connection.md)
- [`integrations.integration_log`](integrations.integration_log.md)
- [`integrations.outbox_dead_letter`](integrations.outbox_dead_letter.md)
- [`integrations.outbox_event`](integrations.outbox_event.md)
- [`integrations.webhook_delivery`](integrations.webhook_delivery.md)
- [`integrations.webhook_endpoint`](integrations.webhook_endpoint.md)

## `inventory`

- [`inventory.batch`](inventory.batch.md)
- [`inventory.category`](inventory.category.md)
- [`inventory.cost_layer`](inventory.cost_layer.md)
- [`inventory.item`](inventory.item.md)
- [`inventory.location`](inventory.location.md)
- [`inventory.reorder_rule`](inventory.reorder_rule.md)
- [`inventory.stock_balance`](inventory.stock_balance.md)
- [`inventory.stock_count`](inventory.stock_count.md)
- [`inventory.stock_count_line`](inventory.stock_count_line.md)
- [`inventory.stock_movement`](inventory.stock_movement.md)
- [`inventory.uom`](inventory.uom.md)
- [`inventory.uom_conversion`](inventory.uom_conversion.md)
- [`inventory.warehouse`](inventory.warehouse.md)

## `laundry`

- [`laundry.job`](laundry.job.md)
- [`laundry.job_event`](laundry.job_event.md)
- [`laundry.job_line`](laundry.job_line.md)
- [`laundry.linen_batch`](laundry.linen_batch.md)
- [`laundry.linen_condition`](laundry.linen_condition.md)
- [`laundry.linen_condition_log`](laundry.linen_condition_log.md)
- [`laundry.linen_condition_transition`](laundry.linen_condition_transition.md)
- [`laundry.linen_exception`](laundry.linen_exception.md)
- [`laundry.linen_type`](laundry.linen_type.md)
- [`laundry.provider`](laundry.provider.md)
- [`laundry.provider_price`](laundry.provider_price.md)

## `notifications`

- [`notifications.notification`](notifications.notification.md)
- [`notifications.notification_delivery`](notifications.notification_delivery.md)
- [`notifications.notification_template`](notifications.notification_template.md)

## `operations`

- [`operations.asset_condition`](operations.asset_condition.md)
- [`operations.asset_condition_log`](operations.asset_condition_log.md)
- [`operations.housekeeping_schedule`](operations.housekeeping_schedule.md)
- [`operations.housekeeping_status`](operations.housekeeping_status.md)
- [`operations.housekeeping_task`](operations.housekeeping_task.md)
- [`operations.housekeeping_task_type`](operations.housekeeping_task_type.md)
- [`operations.maintenance_asset`](operations.maintenance_asset.md)
- [`operations.maintenance_asset_category`](operations.maintenance_asset_category.md)
- [`operations.maintenance_request`](operations.maintenance_request.md)
- [`operations.maintenance_schedule`](operations.maintenance_schedule.md)
- [`operations.maintenance_schedule_run`](operations.maintenance_schedule_run.md)
- [`operations.room_inspection`](operations.room_inspection.md)
- [`operations.room_inspection_item`](operations.room_inspection_item.md)
- [`operations.room_status`](operations.room_status.md)
- [`operations.room_status_log`](operations.room_status_log.md)
- [`operations.work_order`](operations.work_order.md)
- [`operations.work_order_line`](operations.work_order_line.md)

## `organization`

- [`organization.business_registration`](organization.business_registration.md)
- [`organization.legal_entity`](organization.legal_entity.md)
- [`organization.organization`](organization.organization.md)
- [`organization.organization_setting`](organization.organization_setting.md)

## `platform`

- [`platform.module`](platform.module.md)
- [`platform.plan`](platform.plan.md)
- [`platform.plan_module`](platform.plan_module.md)
- [`platform.platform_admin`](platform.platform_admin.md)
- [`platform.platform_setting`](platform.platform_setting.md)
- [`platform.usage_metric`](platform.usage_metric.md)

## `pms`

- [`pms.accommodation_category`](pms.accommodation_category.md)
- [`pms.accommodation_unit`](pms.accommodation_unit.md)
- [`pms.accommodation_unit_attribute`](pms.accommodation_unit_attribute.md)
- [`pms.availability_block`](pms.availability_block.md)
- [`pms.rate`](pms.rate.md)
- [`pms.rate_plan`](pms.rate_plan.md)
- [`pms.rate_plan_version`](pms.rate_plan_version.md)
- [`pms.reservation`](pms.reservation.md)
- [`pms.reservation_change`](pms.reservation_change.md)
- [`pms.reservation_nightly_rate`](pms.reservation_nightly_rate.md)
- [`pms.reservation_status`](pms.reservation_status.md)
- [`pms.reservation_status_transition`](pms.reservation_status_transition.md)
- [`pms.season`](pms.season.md)

## `procurement`

- [`procurement.goods_receipt`](procurement.goods_receipt.md)
- [`procurement.goods_receipt_line`](procurement.goods_receipt_line.md)
- [`procurement.purchase_approval`](procurement.purchase_approval.md)
- [`procurement.purchase_order`](procurement.purchase_order.md)
- [`procurement.purchase_order_line`](procurement.purchase_order_line.md)
- [`procurement.purchase_request`](procurement.purchase_request.md)
- [`procurement.purchase_request_line`](procurement.purchase_request_line.md)
- [`procurement.supplier`](procurement.supplier.md)
- [`procurement.supplier_contact`](procurement.supplier_contact.md)
- [`procurement.supplier_invoice`](procurement.supplier_invoice.md)
- [`procurement.supplier_invoice_line`](procurement.supplier_invoice_line.md)
- [`procurement.supplier_payment_request`](procurement.supplier_payment_request.md)
- [`procurement.supplier_return`](procurement.supplier_return.md)
- [`procurement.supplier_return_line`](procurement.supplier_return_line.md)
- [`procurement.supplier_statement`](procurement.supplier_statement.md)

## `property`

- [`property.department`](property.department.md)
- [`property.property`](property.property.md)
- [`property.property_legal_entity`](property.property_legal_entity.md)
- [`property.property_setting`](property.property_setting.md)

## `restaurant`

- [`restaurant.folio_charge_request`](restaurant.folio_charge_request.md)
- [`restaurant.ingredient_consumption`](restaurant.ingredient_consumption.md)
- [`restaurant.kitchen_ticket`](restaurant.kitchen_ticket.md)
- [`restaurant.kitchen_ticket_line`](restaurant.kitchen_ticket_line.md)
- [`restaurant.meal_package`](restaurant.meal_package.md)
- [`restaurant.meal_package_item`](restaurant.meal_package_item.md)
- [`restaurant.meal_package_revision`](restaurant.meal_package_revision.md)
- [`restaurant.meal_package_revision_item`](restaurant.meal_package_revision_item.md)
- [`restaurant.menu`](restaurant.menu.md)
- [`restaurant.menu_item`](restaurant.menu_item.md)
- [`restaurant.menu_item_price`](restaurant.menu_item_price.md)
- [`restaurant.menu_item_recipe`](restaurant.menu_item_recipe.md)
- [`restaurant.menu_section`](restaurant.menu_section.md)
- [`restaurant.menu_section_item`](restaurant.menu_section_item.md)
- [`restaurant.order_discount`](restaurant.order_discount.md)
- [`restaurant.order_line`](restaurant.order_line.md)
- [`restaurant.order_line_tax`](restaurant.order_line_tax.md)
- [`restaurant.order_status`](restaurant.order_status.md)
- [`restaurant.outlet`](restaurant.outlet.md)
- [`restaurant.payment`](restaurant.payment.md)
- [`restaurant.recipe`](restaurant.recipe.md)
- [`restaurant.recipe_version`](restaurant.recipe_version.md)
- [`restaurant.recipe_version_ingredient`](restaurant.recipe_version_ingredient.md)
- [`restaurant.sales_order`](restaurant.sales_order.md)
- [`restaurant.waste_record`](restaurant.waste_record.md)

## `tenancy`

- [`tenancy.subscription`](tenancy.subscription.md)
- [`tenancy.subscription_change`](tenancy.subscription_change.md)
- [`tenancy.subscription_module`](tenancy.subscription_module.md)
- [`tenancy.subscription_property_fee`](tenancy.subscription_property_fee.md)
- [`tenancy.tenant`](tenancy.tenant.md)
- [`tenancy.tenant_setting`](tenancy.tenant_setting.md)
