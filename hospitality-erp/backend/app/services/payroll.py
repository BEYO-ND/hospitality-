"""Payroll services (DB-12).

HR calculates and approves a run. Finance posts the journal and HR stores only
the returned reference.
"""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import JournalEntry
from app.models.hr import (
    Employee,
    EmployeeAssignment,
    EmployeeCompensation,
    EmploymentContract,
    PayrollComponent,
    PayrollLineDetail,
    PayrollRun,
    PayrollRunLine,
)
from app.models.identity import SensitiveActionApproval


class PayrollError(Exception):
    """Base class for payroll failures."""


async def create_run(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    financial_period_id: uuid.UUID,
    run_type: str,
    period_start: date,
    period_end: date,
    created_by: uuid.UUID,
    run_number: str | None = None,
) -> PayrollRun:
    if period_end < period_start:
        raise PayrollError("period_end must not be before period_start")
    inside = (
        await session.execute(
            text(
                "SELECT 1 FROM finance.financial_period "
                "WHERE id = :id AND start_date <= :start_date AND end_date >= :end_date"
            ),
            {"id": financial_period_id, "start_date": period_start, "end_date": period_end},
        )
    ).first()
    if inside is None:
        raise PayrollError("Payroll period must fall inside the selected financial period")
    run = PayrollRun(
        tenant_id=tenant_id,
        legal_entity_id=legal_entity_id,
        accounting_book_id=accounting_book_id,
        financial_period_id=financial_period_id,
        run_number=run_number or f"PAY-{uuid.uuid4().hex[:8].upper()}",
        run_type=run_type,
        period_start=period_start,
        period_end=period_end,
        created_by=created_by,
    )
    session.add(run)
    await session.flush()
    return run


async def calculate_run(session: AsyncSession, *, run_id: uuid.UUID) -> PayrollRun:
    run = await session.get(PayrollRun, run_id)
    if run is None:
        raise LookupError("Payroll run not found")
    if run.status not in ("draft", "calculated"):
        raise PayrollError("Only a draft or calculated run can be recalculated")

    employees = list(
        (
            await session.execute(
                select(Employee).where(Employee.tenant_id == run.tenant_id, Employee.status == "active").order_by(Employee.employee_number)
            )
        )
        .scalars()
        .all()
    )
    total_gross = Decimal("0")
    total_deductions = Decimal("0")
    for employee in employees:
        contract = (
            await session.execute(
                select(EmploymentContract).where(
                    EmploymentContract.tenant_id == run.tenant_id,
                    EmploymentContract.employee_id == employee.id,
                    EmploymentContract.status == "active",
                )
            )
        ).scalars().first()
        if contract is None:
            continue
        compensations = list(
            (
                await session.execute(
                    select(EmployeeCompensation, PayrollComponent)
                    .join(PayrollComponent, PayrollComponent.id == EmployeeCompensation.payroll_component_id)
                    .where(
                        EmployeeCompensation.tenant_id == run.tenant_id,
                        EmployeeCompensation.employee_id == employee.id,
                        EmployeeCompensation.status == "active",
                        EmployeeCompensation.effective_from <= run.period_end,
                        (EmployeeCompensation.effective_to.is_(None)) | (EmployeeCompensation.effective_to >= run.period_start),
                    )
                )
            ).all()
        )
        assignment = (
            await session.execute(
                select(EmployeeAssignment).where(
                    EmployeeAssignment.tenant_id == run.tenant_id,
                    EmployeeAssignment.employee_id == employee.id,
                    EmployeeAssignment.assignment_type == "primary",
                    EmployeeAssignment.status == "active",
                )
            )
        ).scalars().first()

        gross = contract.base_salary_amount
        deductions = Decimal("0")
        details: list[tuple[PayrollComponent, Decimal]] = []
        for compensation, component in compensations:
            value = compensation.amount
            if value is None:
                value = (contract.base_salary_amount * compensation.percentage).quantize(Decimal("0.0001"))
            if component.component_type == "earning":
                gross += value
                details.append((component, value))
            elif component.component_type == "deduction":
                deductions += value
                details.append((component, value))

        line = (
            await session.execute(
                select(PayrollRunLine).where(PayrollRunLine.payroll_run_id == run.id, PayrollRunLine.employee_id == employee.id)
            )
        ).scalars().first()
        if line is None:
            line = PayrollRunLine(
                tenant_id=run.tenant_id,
                payroll_run_id=run.id,
                employee_id=employee.id,
                cost_center_id=assignment.cost_center_id if assignment else None,
                department_id=assignment.department_id if assignment else None,
                property_id=assignment.property_id if assignment else None,
                created_by=run.created_by,
            )
            session.add(line)
        line.gross_amount = gross.quantize(Decimal("0.0001"))
        line.deductions_amount = deductions.quantize(Decimal("0.0001"))
        line.net_amount = (gross - deductions).quantize(Decimal("0.0001"))
        line.status = "calculated"
        await session.flush()

        for component, value in details:
            existing = (
                await session.execute(
                    select(PayrollLineDetail).where(
                        PayrollLineDetail.payroll_run_line_id == line.id,
                        PayrollLineDetail.payroll_component_id == component.id,
                    )
                )
            ).scalars().first()
            if existing is None:
                session.add(
                    PayrollLineDetail(
                        tenant_id=run.tenant_id,
                        payroll_run_line_id=line.id,
                        payroll_component_id=component.id,
                        amount=value,
                        is_taxable_snapshot=component.is_taxable,
                    )
                )
            else:
                existing.amount = value
        total_gross += line.gross_amount
        total_deductions += line.deductions_amount

    run.total_gross = total_gross.quantize(Decimal("0.0001"))
    run.total_deductions = total_deductions.quantize(Decimal("0.0001"))
    run.total_net = (total_gross - total_deductions).quantize(Decimal("0.0001"))
    run.status = "calculated"
    run.calculated_at = datetime.now(timezone.utc)
    await session.flush()
    return run


async def approve_run(session: AsyncSession, *, run_id: uuid.UUID, approver_id: uuid.UUID) -> PayrollRun:
    run = await session.get(PayrollRun, run_id)
    if run is None:
        raise LookupError("Payroll run not found")
    if run.status != "calculated":
        raise PayrollError("Only a calculated run can be approved")
    now = datetime.now(timezone.utc)
    approval = SensitiveActionApproval(
        tenant_id=run.tenant_id,
        action_code="hr.payroll.approve",
        resource_type="payroll_run",
        resource_id=run.id,
        requested_by=approver_id,
        approved_by=approver_id,
        status="approved",
        requested_at=now,
        decided_at=now,
    )
    session.add(approval)
    await session.flush()
    run.approval_id = approval.id
    run.approved_by = approver_id
    run.approved_at = now
    run.status = "approved"
    await session.flush()
    return run


async def post_run(session: AsyncSession, *, run_id: uuid.UUID, posted_by: uuid.UUID, journal_entry_id: uuid.UUID) -> PayrollRun:
    """Store the reference of a journal posted by Finance."""
    run = await session.get(PayrollRun, run_id)
    if run is None:
        raise LookupError("Payroll run not found")
    if run.status != "approved":
        raise PayrollError("Only an approved run can be posted")
    journal = await session.get(JournalEntry, journal_entry_id)
    if journal is None or journal.status != "posted":
        raise PayrollError("Finance journal must exist and be posted")
    run.journal_entry_id = journal.id
    run.posted_by = posted_by
    run.posted_at = datetime.now(timezone.utc)
    run.status = "posted"
    await session.flush()
    return run
