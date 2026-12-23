# Performance report (login hot path)

Date: 2026-12-23. Scope: the reported 10-20 s login delay, measured before any
change and re-measured after each fix. No authentication, tenant isolation,
password verification or audit requirement was weakened.

## Method

- End-to-end HTTP timing with `curl -w` against the running API (separates TCP
  connect from server time).
- Step-level profiling of the login internals (scrypt, authenticate, tenant
  lookup, membership, session insert, JWT) against the local database.
- Repeatable benchmark: `scripts/bench-login.py` (min / median / p95).
- Database: local PostgreSQL 16 and the configured remote PostgreSQL.

## Bottlenecks found

| # | Finding | Evidence |
|---|---|---|
| 1 | Rate limiter waited on a down Redis: 1 s socket/connect timeout on every request, no fast-fail | `Rate limiter unavailable (TimeoutError)` in the log; request took 1.8 s with a local DB |
| 2 | scrypt password verification (112 ms) ran on the event loop, blocking every concurrent request | measured `scrypt verify (blocking): 112.0 ms` |
| 3 | `authenticate` used two queries (user, then credential) | query log |
| 4 | Login used **two** pooled connections/transactions (credentials + tenant lookup, then a tenant session), and a **third** session for the failed-login audit | code path |
| 5 | Remote database round-trip latency dominates against the configured DB (WAN to the managed PostgreSQL) | 12 s login with 0.2 ms TCP connect: all server-side |

## Changes

1. **Rate limiter fast-fail** (`app/rate_limit.py`): socket timeouts 1 s → 250 ms,
   plus a 5-second breaker after a Redis failure, so a down Redis costs one
   short timeout per 5 s instead of a full second per request.
2. **scrypt off the event loop** (`app/security/passwords.py`,
   `app/services/auth.py`): verification runs in a worker thread
   (`asyncio.to_thread`), so one login no longer stalls all other requests.
   Async helpers are available for hashing paths too.
3. **One query for credentials** (`authenticate`): a single join of user and
   credential.
4. **One connection per login** (`app/main.py`): the credentials check, tenant
   lookup, membership lookup and session creation now share one transaction -
   the tenant context is set with `set_config` in the same session instead of
   opening a second one. The failed-login audit writes in a savepoint of that
   transaction (a broken audit can neither turn a 401 into a 500 nor lose the
   lockout counter).

## Results

| Metric | Before | After | Improvement |
|---|---|---|---|
| Login, local DB, warm (HTTP) | 1.14 - 3.32 s | min 112 ms, median 128 ms, p95 414 ms | ~10-25× |
| Login, configured remote DB (HTTP) | 12.04 s | 10.2 s cold, 3.23 s warm | ~3.7× warm; still network-bound |
| scrypt on the event loop | 112 ms blocking | 0 ms blocking (thread) | concurrency fixed |
| Redis-down penalty per request | ~1000 ms | ≤250 ms, once per 5 s | ~4× |

`scripts/bench-login.py` output against the local API:

```
min=112.1 ms  median=128.5 ms  p95=414.1 ms
```

## Remaining bottlenecks

- **Network distance to the database** is the dominant cost for the remote
  deployment: a login still needs several round trips (credential join, tenant
  lookup, `set_config`, membership, session insert, commit, plus
  `pool_pre_ping`). At WAN latency this is seconds regardless of application
  code. Deploy the API in the same region as the database (and keep the pool
  warm) to reach the <500 ms target there.
- Cold start of the first request after boot still pays connection and
  statement preparation; the pool is warmed by the startup check but the first
  login measured ~1.9 s on a loaded machine.
- Frontend code splitting was measured in a follow-up pass (`npm run build` +
  `npm run check:bundle`): lazy-loading `Login`, `Dashboard` and the shell
  overlays (command palette, account menu, notification inbox, session expiry
  dialog, shortcuts help) reduced the initial entry chunk from **341.9 kB
  (106.1 kB gzip) to 249.8 kB (80.5 kB gzip)** (-27%). Every lazy route chunk
  is under its 120 kB cap (largest: `Reservations` 107.3 kB, which is the only
  consumer of zod and react-hook-form). The build totals 644.0 kB across 46
  chunks; `scripts/check-bundle.mjs` enforces entry ≤300 kB, per-route ≤120 kB
  and total ≤700 kB (the total covers all lazily loaded routes, never loaded
  together in one session). Dashboard load and memory usage were not measured.

## Regression protection

- `tests/test_login_api.py` now fails when a warm in-process login takes longer
  than 2.5 s (generous margin over the measured ~130 ms, tight enough to catch
  a return to multi-second behavior).
- `scripts/bench-login.py` measures any deployed environment:
  `--url --tenant --email --password --runs`.
- `/metrics` exposes pool saturation, queue depth, disk and worker heartbeat.
