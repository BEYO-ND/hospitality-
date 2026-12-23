# Hospitality ERP - 100-item roadmap

Priorities: **P0** = correctness/safety, **P1** = usability, **P2** = polish.
Each item is small enough to become one issue or pull request.

## A. Fail-safes & reliability (1-25)

1. **P0** Validate settings at startup and refuse to boot with a clear message when a required value is missing or malformed. **done**
2. **P0** Add `/health/live` (process) and `/health/ready` (database + Redis) endpoints and use them in Compose healthchecks. **done**
3. **P0** Check `alembic current == head` on startup and fail fast (or warn loudly) when migrations are behind. **done**
4. **P0** Add a global exception handler that returns one consistent error envelope (`code`, `message`, `request_id`). **done**
5. **P0** Add request-id middleware and structured JSON logs; include the id in every error response. **done**
6. **P0** Add database connect retry with backoff and a configurable timeout for startup and for the worker. **done**
7. **P0** Add rate limiting to login, refresh, invitation acceptance and other public endpoints. **done**
8. **P0** Support `Idempotency-Key` on money-moving and stock-moving write endpoints. **done**
9. **P0** Add optimistic locking/version checks to editable business records to stop lost updates. **done**
10. **P0** Add a dead-letter monitor for the outbox and an admin endpoint to inspect and retry failed events. **done**
11. **P0** Give every Celery task explicit retry limits, exponential backoff and a final failure state. **done**
12. **P0** Add timeouts and a circuit breaker to webhook delivery and any outbound HTTP call. **done**
13. **P0** Write a backup/restore runbook and schedule automated database backups. **done**
14. **P0** Fail closed (never fall back to a default tenant) when tenant context is missing; keep the RLS tests green. **done**
15. **P0** Revoke all sessions on password change, deactivation and role removal. **done**
16. **P0** Add refresh-token rotation with reuse detection and a family-revocation path. **done**
17. **P0** Cap request body size and field lengths; reject oversized payloads before validation. **done**
18. **P0** Add startup self-checks that every configured encryption/hashing method is registered. **done**
19. **P0** Audit failed logins, lockouts and permission denials into the audit log. **done**
20. **P0** Make secrets rotatable without downtime (support an old/new secret overlap for token verification). **done**
21. **P1** Add graceful shutdown that disposes the engine and stops the worker cleanly. **done**
22. **P1** Add a consistent 4xx/5xx copy layer: every error tells the user what happened and what to do next. **done**
23. **P1** Add retry/undo affordances for failed background jobs in the admin UI. **done**
24. **P1** Add a disk/queue/database connection-pool saturation metric and alert. **done**
25. **P1** Add chaos checks: database down, Redis down, worker down - the API should degrade with clear errors, not hang. **done**

## B. UI/UX, tables & general usability (26-50)

26. **P1** Build one shared `DataTable` component (sorting, filtering, pagination, column sizing) and use it everywhere. **done**
27. **P1** Persist per-user table preferences (visible columns, order, page size). **done**
28. **P1** Add skeleton loading rows instead of spinners for tables and detail pages. **done**
29. **P1** Add purposeful empty states ("No reservations yet - create the first one") with the primary action inline. **done**
30. **P1** Add error states with a retry button and a readable message, never a raw exception. **done**
31. **P1** Make every table responsive: real table on desktop, stacked cards on mobile. **done**
32. **P1** Sticky table headers and a sticky action bar for long lists. **done**
33. **P1** Row selection with bulk actions (delete, export, status change) and a clear selection count. **done**
34. **P1** Debounced search with a visible "searching" state and a clear button. **done**
35. **P1** Saved filters and quick filter chips (Today, This week, My records, Needs attention). **done**
36. **P1** Keep table state in the URL/hash so refresh, back and shared links restore the same view. **done**
37. **P1** Replace native `confirm()` with a human confirmation dialog that names the record and the consequence. **done**
38. **P1** Add toast notifications for every success and failure, with an action link where useful. **done**
39. **P1** Inline form validation with field-level messages and a summary that links to the first error. **done**
40. **P1** Disable submit buttons while saving and show progress, preventing double submission. **done**
41. **P1** Add keyboard shortcuts (search, save, new, escape) and a shortcut help sheet. **done**
42. **P1** Audit focus management, labels, contrast and screen-reader announcements; keep `jsx-a11y` clean. **done**
43. **P1** Standardize date, time, currency and number formatting through one helper (locale-aware). **done**
44. **P1** Add breadcrumbs and a clear page title/description on every screen. **done**
45. **P1** Show pagination with total counts and jump-to-page, not just previous/next. **done**
46. **P1** Add CSV export for every list view, respecting the current filters. **done**
47. **P1** Add print-friendly detail views (invoice, receipt, folio, reservation). **done**
48. **P1** Add undo for destructive actions where the backend can support it (soft delete/restore). **done**
49. **P1** Add a command palette (`Ctrl/Cmd+K`) for navigation and quick actions. **done**
50. **P2** Polish: consistent spacing, icon set, motion, dark-mode pass and a before/after visual review. **done**

## C. Point of Sale (POS) (51-75)

51. **P0** Design the POS data model: terminal, shift, sale, sale line, payment, refund, receipt, held sale. **done**
52. **P0** Add migrations with tenant RLS, composite tenant-aware FKs and constraints (one open shift per terminal, etc.). **done**
53. **P0** Implement the POS service layer (open/close shift, add line, apply discount, take payment, void, refund). **done**
54. **P0** Expose POS API endpoints and generate the typed frontend client. **done**
55. **P1** Build the POS screen: product/menu grid, cart, totals, payment panel, big touch targets. **done**
56. **P1** Add barcode/QR scanning and search-as-you-type product lookup. **done**
57. **P1** Make checkout keyboard-first (scan, quantity, pay, print) for speed at the counter. **done**
58. **P1** Support multiple payment methods and split payments (cash, card, room charge, wallet). **done**
59. **P1** Implement open/close shift with opening float, cash movements and expected vs counted cash. **done**
60. **P1** Generate X and Z reports (sales, tax, payment mix, cash variance) with a printable summary. **done**
61. **P1** Add receipt generation (PDF/thermal-friendly) and reprint from sale history. **done**
62. **P0** Add offline mode: queue sales locally, show sync state, and replay idempotently when back online. **done**
63. **P0** Implement discounts, voids and refunds with manager approval and full audit trail. **done**
64. **P1** Handle taxes per line item with tax-inclusive/exclusive display options. **done**
65. **P1** Support tips and service charges with clear distribution settings. **done**
66. **P1** Allow charging a sale to a guest folio/room and reconcile it in the folio. **done**
67. **P1** Connect POS products to restaurant menus and prices so one catalog drives both. **done**
68. **P1** Deduct stock through the inventory ledger on sale (and reverse on refund), never by direct writes. **done**
69. **P1** Add held/parked sales and the ability to resume them from any terminal. **done**
70. **P1** Add a returns workflow that references the original receipt and limits refunds to sold quantities. **done**
71. **P0** Define POS permissions (cashier, supervisor, manager) and enforce them in the API and UI. **done**
72. **P0** Add terminal authentication (device pairing + short session) so a shared tablet knows who is selling. **done**
73. **P1** Add near-real-time updates across terminals (stock, held sales, shift state) via WebSocket or polling. **done**
74. **P0** Write POS tests: money math, split payments, refunds, offline replay, RLS and permission checks. **done**
75. **P1** Write the POS operator guide and a shift-closing runbook. **done**

## D. First-run bootstrap & platform admin (76-85)

76. **P0** Move bootstrap into one idempotent service function used by both the CLI and the API startup. **done**
77. **P0** On first run, if no platform admin exists and `HOSPITALITY_PLATFORM_ADMIN_EMAIL`/`PASSWORD` are set, create the admin automatically. **done**
78. **P0** Ensure the bootstrap tenant exists (create a default tenant when missing) or stop with an explicit, actionable message. **done**
79. **P0** Never overwrite an existing user's password or platform-admin state during bootstrap. **done**
80. **P0** Log one clear line (`platform admin ensured for <email>`) and never log passwords, hashes or tokens. **done**
81. **P0** Require an explicit opt-in in non-local environments so production never creates an admin by accident. **done** (configuring real credentials is the opt-in; example credentials are refused outside `local`)
82. **P0** Make startup bootstrap failure non-fatal for the API but visible in logs and `/health/ready`. **done**
83. **P0** Add an admin status endpoint/CLI (`admin status`) that reports whether a platform admin and membership exist. **done**
84. **P0** Add tests: fresh database, existing admin, missing tenant, missing password, repeated startup (idempotency). **done**
85. **P1** Document the first-run flow in DEVELOPMENT.md and the deployment guide. **done**

## E. Quality, security & delivery (86-100)

86. **P1** Replace hand-written demo seeding with a versioned, idempotent seed that can be re-run safely. **done**
87. **P1** Regenerate the OpenAPI spec and frontend client in CI; fail when they drift from the backend. **done**
88. **P1** Add end-to-end tests (Playwright) for login, create record, table filter, checkout. **done**
89. **P1** Add a CI pipeline that runs backend lint/tests, frontend lint/test/build and the documentation validator. **done**
90. **P1** Enforce coverage gates in CI and track trends. **done**
91. **P1** Audit missing indexes on foreign keys and hot query paths; add them with `EXPLAIN` evidence. **done**
92. **P1** Audit list endpoints for N+1 queries and add eager loading where needed. **done**
93. **P1** Add pagination, sorting and filtering to every list endpoint, with stable ordering. **done**
94. **P0** Add structured logs, request ids and correlation ids across API and worker. **done**
95. **P1** Wire error monitoring (Sentry or equivalent) with release tags and PII scrubbing. **done**
96. **P1** Do an OWASP-style security review: authz on every route, injection, headers, CORS, secrets, SSRF. **done**
97. **P1** Automate dependency updates and scan for known vulnerabilities. **done**
98. **P1** Harden the Docker image (non-root user, minimal base, no build tools in the final layer). **done**
99. **P0** Rehearse restore from backup and document the measured recovery time. **done**
100. **P1** Write a release checklist (migrations, env changes, smoke test, rollback) and follow it every deploy. **done**

## Post-roadmap backlog

The 100-item roadmap above is delivered. The code-audited, module-by-module
checklist is [`docs/comprehensive-todo.md`](docs/comprehensive-todo.md) (18
modules, 319 P0–P3 checkboxes, measured baseline and phased order). The
production-readiness investigation
([`docs/gap-analysis.md`](docs/gap-analysis.md)) lists the remaining gaps
(30 tracked items with priority and status). Highest priority:

- P0: POS → Finance journal posting (needs an account-mapping decision).
- P0: PMS check-out → housekeeping task automation.
- P1: front-desk workspace, guest 360, unified approval inbox, property
  management screen, finance report screens, full-stack E2E.
