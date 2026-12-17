# Infrastructure

**Document ID:** TECH-02
**Status:** Architecture baseline. Provider-specific configuration is written at implementation.

The deployable topology is drawn in **A10** (`01-architecture/deployment/A10-production-deployment.mmd`).

---

## 1. Environments

| Environment | Purpose | Status |
|---|---|---|
| Local | Development with Docker Compose: PostgreSQL, Redis, API, worker, web | To be built |
| Production | AWS deployment per A10 | To be built |

A separate staging environment is not fixed by this blueprint; add it if the owner requires pre-production verification.

---

## 2. Production topology (summary of A10)

| Area | Components |
|---|---|
| CI/CD | GitHub Actions (test, build, push) → container registry |
| Edge | DNS → CDN/static hosting → load balancer |
| Application | API service container (FastAPI modular monolith) + worker container (Celery) |
| Data | Managed PostgreSQL (primary + read replica), managed Redis, S3-compatible object storage |
| Platform | Secrets manager, monitoring/logging/alarms, per-region backups |

The application and data stacks are repeated per tenant region. The tenant region tag (R-15) selects the regional stack; it does not replicate data across regions in v1.

---

## 3. Isolation and data

- PostgreSQL hosts all tenants with `tenant_id` + RLS; there is no database per tenant.
- The API derives tenant context from the verified membership and sets it on the session; it never trusts a request-body `tenant_id`.
- Workers and webhook consumers set the same verified context from the event envelope.
- Backups are encrypted and restored into an isolated environment before promotion (G06).
- Secrets live in a secrets manager; the database stores only secret references (G07).

---

## 4. Availability and recovery

- Read replica is used for approved reporting read models only.
- Backup and restore are per tenant region; restore drills must pass before go-live.
- RPO, RTO and scaling targets are **not fixed** by this blueprint; they depend on owner requirements.

---

## 5. Observability

- Centralized logs, metrics and alarms for API, workers, PostgreSQL and Redis.
- Outbox lag, dead-letter count, failed webhook deliveries and failed payment callbacks are alarm-worthy signals.
- Audit data (`audit.platform_audit_log`) is application-level and separate from infrastructure logs.

---

## 6. Explicit non-integrations

- No external identity provider.
- No FX rate provider.
- No payment gateway or bank feed inside the data model (payment processor and bank are technical infrastructure with verified, idempotent interfaces).
- No external laundry, delivery or business-platform integration.
- No QR/RFID hardware.
