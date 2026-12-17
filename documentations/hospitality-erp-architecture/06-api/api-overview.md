# API Overview

**Document ID:** API-00
**Status:** Blueprint conventions. No API is implemented yet.

---

## 1. Style

- REST over HTTPS, JSON payloads, UTF-8.
- Resource paths use lowercase plural nouns, e.g. `/reservations`, `/folios/{folioId}/lines`.
- State changes use explicit sub-resources or actions, e.g. `POST /reservations/{id}/check-in`.
- One versioned prefix: `/api/v1` (R-17 confirmed 2026-12-17).
- OpenAPI 3.1 is the contract source; the endpoint catalog here is a blueprint index, not the full schema.

---

## 2. Authentication and tenant context

- `Authorization: Bearer <access token>`.
- The access token identifies the global user and the selected tenant membership.
- `tenant_id` is **always derived server-side** from the verified membership. A `tenant_id` in a path, query or body is never trusted for row selection (G01).
- Session strategy is **R-11 confirmed**: server-side sessions with short-lived access tokens (`identity.user_session`).
- Platform administrators use a separate platform context and never disable RLS (E14).

---

## 3. Authorization

- Deny by default. A permission code such as `pms.reservation.create` is required per endpoint.
- Permissions are the union of active membership roles; no deny rows exist in v1 (G03).
- Data scope is resolved separately: tenant-wide grants plus property/department scoped assignments (R-12 confirmed 2026-12-17).
- Sensitive actions additionally require an approval record when the tenant policy demands it (G04).

---

## 4. Idempotency and concurrency

- Mutating cross-module calls accept `Idempotency-Key`; the key is unique per tenant, source module and operation.
- Database idempotency keys exist on folio lines, payments, stock movements, journal sources, restaurant orders and SaaS payments.
- Concurrent updates use optimistic concurrency (`If-Match` with `updated_at` or a version field) where a logical model tracks versions.

---

## 5. Error model

| HTTP | Meaning |
|---:|---|
| 400 | Malformed request |
| 401 | Missing or invalid authentication |
| 403 | Authenticated but permission not granted |
| 404 | Not found in the current tenant (never reveal another tenant's row) |
| 409 | Business conflict: overlap, closed period, duplicate, immutable row, cap exceeded |
| 422 | Semantic validation failure |
| 429 | Rate limit (limits are not yet decided) |

Error bodies return a stable `code`, a human `message` and optional `details`. Business-rule violations never surface as 500s.

---

## 6. Pagination, filtering and sorting

- Cursor pagination by default: `?limit=&cursor=`.
- Filters are explicit query parameters; arbitrary column filtering is not exposed.
- Sort fields are allow-listed.

---

## 7. Externals and webhooks

- Outbound webhooks are configured per tenant in `integrations.webhook_endpoint` with a secret reference (never the secret itself).
- Webhook deliveries are idempotent on `(event_id, endpoint_id)`.
- Provider callbacks (payment processor, email/SMS) are verified and idempotent by provider reference.
- No third-party business-platform integration is part of v1.

---

## 8. Non-goals

- No GraphQL, gRPC or public event streaming in v1.
- No cross-tenant endpoints.
- No direct API access to another module's tables; modules call approved interfaces.
- No API that lets a client choose `tenant_id` freely.
