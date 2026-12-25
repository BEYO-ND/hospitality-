r"""Canonical API permission catalog.

Regenerate with:
grep -rhoE 'require_permission\("[a-z_.]+"\)' app | sed 's/require_permission("//; s/")//' | sort -u
"""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import Permission
from app.services.modules import module_code_for

API_PERMISSIONS = [
    "audit.read",
    "finance.account.create",
    "finance.account.read",
    "finance.ap_invoice.create",
    "finance.ap_invoice.read",
    "finance.ar_invoice.create",
    "finance.ar_invoice.read",
    "finance.bank_account.create",
    "finance.bank_account.read",
    "finance.expense.pay",
    "finance.journal.create",
    "finance.journal.post",
    "finance.journal.read",
    "finance.payment.read",
    "finance.payment.record",
    "finance.payroll.post",
    "finance.period.close",
    "finance.period.manage",
    "finance.period.read",
    "finance.period.reopen",
    "finance.reconciliation.create",
    "finance.reconciliation.read",
    "finance.refund.process",
    "guests.deposit.apply",
    "guests.folio.read",
    "guests.folio.void_line",
    "guests.payment.record",
    "guests.profile.create",
    "guests.profile.read",
    "guests.profile.update",
    "guests.refund.approve",
    "guests.refund.request",
    "hr.attendance.record",
    "hr.expense.approve",
    "hr.expense.create",
    "hr.leave.approve",
    "hr.leave.request",
    "hr.leave_type.create",
    "hr.leave_type.read",
    "hr.payroll.approve",
    "hr.payroll.calculate",
    "hr.payroll.create",
    "hr.payroll.read",
    "hr.shift.create",
    "hr.shift.read",
    "identity.membership.deactivate",
    "identity.membership.invite",
    "identity.membership.read",
    "identity.membership_role.assign",
    "identity.permission.read",
    "identity.role.create",
    "identity.role.read",
    "identity.role.update",
    "identity.user.create",
    "identity.user.read",
    "identity.user.reset_password",
    "identity.user.update",
    "inventory.balance.read",
    "inventory.category.read",
    "inventory.count.create",
    "inventory.count.post",
    "inventory.count.read",
    "inventory.item.create",
    "inventory.item.read",
    "inventory.location.create",
    "inventory.location.read",
    "inventory.movement.create",
    "inventory.movement.read",
    "inventory.uom.create",
    "inventory.uom.read",
    "inventory.warehouse.create",
    "inventory.warehouse.read",
    "laundry.condition.change",
    "laundry.job.complete",
    "laundry.job.create",
    "laundry.job.dispatch",
    "laundry.job.read",
    "laundry.job.receive",
    "laundry.linen_type.create",
    "operations.housekeeping.assign",
    "operations.housekeeping.complete",
    "operations.housekeeping.create",
    "operations.housekeeping.read",
    "operations.inspection.create",
    "operations.room_status.read",
    "organization.create",
    "organization.legal_entity.create",
    "organization.legal_entity.read",
    "organization.read",
    "platform.billing.issue",
    "platform.billing.manage",
    "platform.billing.read",
    "platform.subscription.change",
    "platform.subscription.manage",
    "platform.subscription.read",
    "pms.category.create",
    "pms.category.read",
    "pms.unit.create",
    "pms.unit.read",
    "pms.availability_block.create",
    "pms.availability_block.read",
    "pms.availability_block.release",
    "pms.rate.create",
    "pms.rate_plan.create",
    "pms.rate_plan.read",
    "pms.rate_plan.version",
    "pms.rate.read",
    "pms.reservation.cancel",
    "pms.reservation.checkin",
    "pms.reservation.checkout",
    "pms.reservation.confirm",
    "pms.reservation.create",
    "pms.reservation.no_show",
    "pms.reservation.read",
    "pms.reservation.update",
    "pos.discount.apply",
    "pos.payment.take",
    "pos.refund.approve",
    "pos.refund.request",
    "pos.sale.create",
    "pos.sale.read",
    "pos.sale.void",
    "pos.shift.close",
    "pos.shift.open",
    "pos.terminal.manage",
    "procurement.order.create",
    "procurement.order.issue",
    "procurement.order.read",
    "procurement.receipt.create",
    "procurement.request.approve",
    "procurement.request.create",
    "procurement.request.read",
    "procurement.request.submit",
    "procurement.supplier.create",
    "procurement.supplier.read",
    "property.create",
    "property.department.create",
    "property.department.read",
    "property.legal_entity.create",
    "property.legal_entity.read",
    "property.read",
    "reporting.read",
    "restaurant.kitchen.update",
    "restaurant.menu_item.create",
    "restaurant.order.cancel",
    "restaurant.order.charge_folio",
    "restaurant.order.complete",
    "restaurant.order.create",
    "restaurant.order.read",
    "restaurant.order.submit",
    "tenancy.setting.update",
]



async def ensure_api_permissions(session: AsyncSession) -> list[uuid.UUID]:
    """Create any missing catalog permission and return every id (batched)."""
    rows = (
        await session.execute(select(Permission.code, Permission.id).where(Permission.code.in_(API_PERMISSIONS)))
    ).all()
    ids = {code: permission_id for code, permission_id in rows}
    missing = [code for code in API_PERMISSIONS if code not in ids]
    for code in missing:
        session.add(Permission(code=code, module_code=module_code_for(code)))
    if missing:
        await session.flush()
        rows = (
            await session.execute(
                select(Permission.code, Permission.id).where(Permission.code.in_(API_PERMISSIONS))
            )
        ).all()
        ids = {code: permission_id for code, permission_id in rows}
    return [ids[code] for code in API_PERMISSIONS]


# Standard POS roles. Supervisors inherit cashiers, managers inherit supervisors.
POS_CASHIER_PERMISSIONS = [
    "guests.folio.read",
    "pos.payment.take",
    "pos.sale.create",
    "pos.sale.read",
    "pos.shift.open",
]
POS_SUPERVISOR_PERMISSIONS = [
    *POS_CASHIER_PERMISSIONS,
    "pos.discount.apply",
    "pos.refund.request",
    "pos.sale.void",
    "pos.shift.close",
]
POS_MANAGER_PERMISSIONS = [
    *POS_SUPERVISOR_PERMISSIONS,
    "pos.refund.approve",
    "pos.terminal.manage",
]
POS_ROLE_TEMPLATES: dict[str, list[str]] = {
    "pos-cashier": POS_CASHIER_PERMISSIONS,
    "pos-supervisor": POS_SUPERVISOR_PERMISSIONS,
    "pos-manager": POS_MANAGER_PERMISSIONS,
}
