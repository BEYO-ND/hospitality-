"""Test bootstrap: keep the suite off the shared database configured in .env.

The application, CLI, Alembic and worker all read ``.env`` (see
``app/settings.py``). The test suite, however, creates and deletes tenants,
users and ledger rows, so it must not silently run against whatever database a
developer has configured there. Tests target the local PostgreSQL instance
described in DEVELOPMENT.md unless ``HOSPITALITY_DATABASE_URL`` is explicitly
exported.
"""
import os

os.environ.setdefault(
    "HOSPITALITY_DATABASE_URL",
    "postgresql+asyncpg://hospitality:hospitality@localhost:5432/hospitality",
)
# The API tests use the local-only header shortcuts (X-Tenant-Id / X-Membership-Id).
os.environ.setdefault("HOSPITALITY_ENVIRONMENT", "local")
# Rate limiting talks to Redis; its own tests use a fake client.
os.environ.setdefault("HOSPITALITY_RATE_LIMIT_ENABLED", "false")
