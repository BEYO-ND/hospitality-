# ADR 0004 - Immutability by trigger

**Status:** Accepted

## Context
The blueprint requires posted journals, posted stock movements and the audit log to be immutable, not merely by convention.

## Decision
Database triggers enforce it:
- `finance.prevent_posted_entry_change` blocks updates/deletes of posted or reversed entries; the only allowed change is the `posted -> reversed` status marker with every other column unchanged.
- `finance.prevent_posted_line_change` blocks changes to lines of posted entries.
- `finance.check_journal_balanced` refuses posting an entry with no lines or unequal debit/credit totals.
- `audit.prevent_audit_change` blocks every update/delete of the audit log.

## Consequences
- Corrections are reversal/adjustment rows, never edits.
- Tests that must clean up immutable rows disable the trigger transactionally as owner and restore it immediately.
