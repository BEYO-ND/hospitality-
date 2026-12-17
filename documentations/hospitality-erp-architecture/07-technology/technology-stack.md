# Technology Stack

**Document ID:** TECH-01
**Status:** Architecture baseline. No application code exists yet; exact dependency versions are pinned at implementation.

---

## 1. Principles

- Modular monolith first (R-03); no microservices without a demonstrated need.
- PostgreSQL is the only system of record for business data.
- One currency per tenant (R-07); one region tag per tenant (R-15).
- Tenant isolation is enforced by RLS plus application authorization, not by separate databases per tenant.
- No external identity provider, FX provider, payment gateway, bank feed or business-platform integration is assumed.
- Technical infrastructure (payment processor, bank, email/SMS, object storage) is integrated only through narrow, idempotent interfaces.

---

## 2. Backend

| Layer | Choice | Notes |
|---|---|---|
| Language | Python | Baseline |
| API framework | FastAPI | Versioned REST/OpenAPI |
| ORM | SQLAlchemy 2 | Async session per request |
| Validation | Pydantic | Request/response schemas |
| Migrations | Alembic | One migration history |
| Auth | Internal JWT/access-token handling | Session strategy is R-11 (proposed) |
| Authorization | Permission codes per endpoint | Deny by default |
| Background jobs | Celery workers | Outbox dispatcher, projections, notifications |
| Broker/cache | Redis | Not a business database |

---

## 3. Frontend

| Layer | Choice | Notes |
|---|---|---|
| Framework | React | Baseline |
| Language | TypeScript | Strict mode |
| Build | Vite | Baseline |
| Styling | Tailwind CSS + shadcn/ui | Baseline |
| Data fetching | TanStack Query | Server state |
| Local state | Zustand | Client state |
| Forms | React Hook Form + Zod | Validation mirrors API |

---

## 4. Data and messaging

| Concern | Choice | Notes |
|---|---|---|
| Primary database | PostgreSQL | 18 logical schemas, UUID PKs, `tenant_id`, RLS, composite tenant-aware FKs |
| Messaging | Transactional outbox | `integrations.outbox_event`; idempotent consumers |
| Webhooks | Tenant-configured endpoints | Secret references only |
| Object storage | S3-compatible | Documents, attachments; no business truth stored there |
| Reporting | Derived read models | Async projection is R-18 (confirmed) |

---

## 5. Documentation toolchain

The documentation and diagram toolchain is separate from the application runtime: Node.js, Mermaid CLI, PlantUML, Graphviz, Google Chrome, Python and Pandoc. See `development-environment.md` (TECH-03) for verified versions.

---

## 6. Version policy

- The baseline names in this document are architectural choices, not a lock file.
- Exact versions are pinned in the repository when implementation begins.
- An upgrade that changes an architectural assumption (for example a database that no longer supports RLS) requires a new decision.
- No application runtime is installed in this documentation workspace.
