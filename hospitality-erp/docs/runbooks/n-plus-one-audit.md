# N+1 query audit

Scan the backend for awaited database lookups inside loops:

```bash
cd hospitality-erp
python3 scripts/audit-n-plus-one.py            # defaults to backend/app
```

The scan is a heuristic: every hit is reviewed and either batched or accepted
with a reason.

## Fixed

| Location | Before | After |
|---|---|---|
| `app/permissions.py` `ensure_api_permissions` | one `SELECT` + flush per permission code | one `SELECT ... WHERE code IN (...)`, one flush for all missing rows |
| `app/services/notifications.py` `enqueue_webhook_deliveries` | one `SELECT` per endpoint | one `SELECT` of existing endpoint ids per event |
| `app/services/pos.py` `_issue_sold_stock` / `_reverse_refunded_stock` | `session.get(Item)` per sale line | one `SELECT ... WHERE id IN (...)` for all lines |

## Accepted (per item by design)

- `app/workers/outbox_dispatcher.py` `dispatch_due_events`: each event is
  locked, published and updated individually - that is the unit of work.
- `app/services/payroll.py` `calculate_run`: one employee at a time, with
  per-employee balances and components; batching it would change the domain
  logic, not just the query.
- `app/services/billing.py` `aggregate_usage`: one rate resolution per
  (property, metric) bucket, bounded by the number of buckets.
- `app/services/finance.py`, `inventory.py`, `procurement.py`, `pos.py`
  (`create_refund`, `ensure_standard_roles`): small, bounded loops over the
  lines of one document or a one-off role setup.
- `app/services/tokens.py` `decode_pos_pairing_token`: iterates candidate keys
  for rotation support, not rows.

Re-run the scan after adding list endpoints: a new hit in a list/read path is
usually a real N+1.
