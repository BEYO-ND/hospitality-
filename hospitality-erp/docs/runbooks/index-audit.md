# Index audit (foreign keys and hot paths)

Run the audit against the database in `.env` (or pass `HOSPITALITY_DATABASE_URL`):

```bash
cd hospitality-erp
./scripts/audit-fk-indexes.sh            # per-schema summary
./scripts/audit-fk-indexes.sh --detail   # every uncovered FK
```

An FK counts as covered when an index has its columns as the **leading** columns
in the same order (`indkey` is normalized because PostgreSQL stores it
0-based). Expression and partial indexes are matched by key columns only, so a
human still reviews whether the predicate fits the query.

## Triage policy

Not every FK deserves an index: every index costs writes and space.

1. **Add** an index when a query filters/joins on the FK (ledger lookups,
   dispatcher scans, permission resolution, session and audit reads).
2. **Skip** `created_by` / `approved_by` / `posted_by`-style audit columns unless
   there is an actual "my records" screen.
3. **Prefer** one composite index over several single-column ones when the
   query always filters by tenant plus the FK.
4. **Review** partial indexes for queue tables (only the due rows are read).

The audit currently reports most FKs as uncovered. That is expected for a schema
built around RLS and composite tenant keys, and it is a backlog, not a defect:
the indexes below are the ones backed by real queries.

## Added in `0048_hot_path_indexes`

| Index | Query it serves |
|---|---|
| `identity.ix_membership_tenant_user (tenant_id, user_id)` | login / principal resolution |
| `identity.ix_user_credential_user (user_id)` | `authenticate()` loads the credential |
| `integrations.ix_outbox_due (tenant_id, next_attempt_at, created_at) WHERE status IN ('pending','failed')` | outbox dispatcher |
| `integrations.ix_webhook_delivery_status (tenant_id, status)` | retrying failed deliveries |
| `audit.ix_platform_audit_log_tenant_time (tenant_id, performed_at DESC)` | audit listing |

## EXPLAIN evidence (local database)

With `SET enable_seqscan = off` (the tables are small, so the planner needs the
nudge to show which index it *can* use):

```text
EXPLAIN SELECT event_id FROM integrations.outbox_event
WHERE tenant_id = :tid AND status IN ('pending','failed')
  AND next_attempt_at <= now() ORDER BY created_at LIMIT 100 FOR UPDATE SKIP LOCKED;

Limit
  -> LockRows
     -> Sort  (Sort Key: created_at)
        -> Index Scan using ix_outbox_due on outbox_event
           Index Cond: (tenant_id = :tid AND next_attempt_at <= now())
           Filter: status = ANY ('{pending,failed}')
```

```text
EXPLAIN SELECT id FROM identity.tenant_membership
WHERE tenant_id = :tid AND user_id = :uid;

Index Only Scan using ix_membership_tenant_user on tenant_membership
  Index Cond: (tenant_id = :tid AND user_id = :uid)
```

```text
EXPLAIN SELECT id FROM audit.platform_audit_log
WHERE tenant_id = :tid ORDER BY performed_at DESC LIMIT 100;

Limit
  -> Index Scan using ix_platform_audit_log_tenant_time on platform_audit_log
     Index Cond: (tenant_id = :tid)
```

Re-run the audit after adding a query to a screen: if it filters on an FK, the
column should leave the `--detail` list.
