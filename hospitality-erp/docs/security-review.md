# Security review (OWASP-style)

Scope: the FastAPI backend, its database access and the browser-facing
surface. Reviewed against the OWASP Top 10 / API Security Top 10.

## 1. Authorization on every route

- Tenant routes are guarded by `require_permission("<code>")`; platform routes
  by `require_platform_admin`; public routes are explicitly listed.
- The guard now tags its dependency (`permission_code`), and
  `tests/test_security.py::test_every_route_is_authorized` walks every
  `APIRoute` and fails when a route has no guard and is not on the reviewed
  list:
  - public: `/health*`, `/metrics`, login, refresh, invitation acceptance,
    POS pairing session;
  - authenticated-only (no permission): logout, change-password,
    `/me/permissions`;
  - `/tenant-settings` (GET): reads are RLS-scoped to the caller's own tenant.
- Tenant isolation is enforced by forced RLS + `app.tenant_id` (audited by the
  185-table test), not by the frontend.
- Role assignment refuses to grant a role carrying permissions the assigner
  does not hold (`403`).
- A refund cannot be approved by the user who requested it.

## 2. Injection

- All SQL goes through SQLAlchemy Core/ORM bound parameters; the only
  `text(f"...")` uses interpolate a constant (`ZERO_UUID`) in models.
- Request payloads are validated by Pydantic with length caps and enums
  (`Literal`, `EmailStr`, UUID types).
- Raw SQL in migrations is static DDL.

## 3. Security headers (added)

`security_headers_middleware` sets on every response:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`
  (dropped for the Swagger docs page, which loads CDN assets)
- `Strict-Transport-Security` outside `local` (TLS terminates in front).

## 4. CORS

No cross-origin access by default. `HOSPITALITY_CORS_ORIGINS` (JSON list) adds
`CORSMiddleware` only when an operator explicitly configures origins; the
frontend is served same-origin behind the same reverse proxy.

## 5. Secrets

- `.env` is gitignored; only `.env.example` is committed, with placeholder
  values.
- Secrets are never logged or returned: errors expose only a code, message,
  hint and request id; the PII scrubber removes credentials before any error
  report leaves the process.
- `HOSPITALITY_SECRET_KEY` can be rotated with an overlap window
  (`HOSPITALITY_SECRET_KEY_PREVIOUS`).
- Refresh tokens are stored as SHA-256 hashes only; password hashes are
  self-describing (scrypt default) and pluggable.

## 6. SSRF

Tenant-supplied outbound URLs (webhook endpoints) are validated by
`app/security/urls.py`: only `https` (http is allowed in `local`), a required
host, and rejection of `localhost`, `*.local`, `*.internal`, metadata hosts and
any literal non-global IP (loopback, private, link-local, multicast, reserved).
Hostnames are not resolved at write time; **the sender must re-check the
resolved address at delivery time** to stop DNS rebinding - required when a
real HTTP sender is added.

## 7. Authentication and sessions

- Short-lived JWT access tokens (HS256, fixed algorithm), opaque rotating
  refresh tokens with reuse detection and family revocation.
- Account lockout after repeated failures; login attempts audited.
- Password change and role/membership removal revoke sessions.
- Shared POS tablets use short cashier sessions bound to a paired terminal.
- No cookies are used for the API, so CSRF does not apply; bearer tokens are
  never embedded in URLs.

## 8. Other findings / accepted risks

- Public auth endpoints are Redis-rate-limited; if Redis is down the limiter
  fails open (availability over lockout) and logs a warning.
- Idempotency, rate limiting and circuit breakers fail open by design.
- `GET /tenant-settings` is readable by any member of the tenant.
- The remaining uncovered FK indexes are write-cost trade-offs, documented in
  `docs/runbooks/index-audit.md`.
- Dependency and container scanning are handled by the update/scan item; the
  Docker image runs as root today (tracked in the roadmap).
