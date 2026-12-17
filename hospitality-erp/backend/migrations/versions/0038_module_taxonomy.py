"""Resolve R-23: letter taxonomy for module codes.

Seeds the 14 business modules A-N, moves permission module codes from their
domain prefix to the owning module letter and adds the deferred foreign key.

Revision ID: 0038_module_taxonomy
Revises: 0037_audit_platform_scope
Create Date: 2026-12-18
"""
from alembic import op

revision = "0038_module_taxonomy"
down_revision = "0037_audit_platform_scope"
branch_labels = None
depends_on = None

MODULES = [
    ("A", "Platform and SaaS", True),
    ("B", "Organization", True),
    ("C", "Identity and Security", True),
    ("D", "PMS", False),
    ("E", "Restaurant and POS", False),
    ("F", "Inventory", False),
    ("G", "Procurement", False),
    ("H", "Finance", False),
    ("I", "Laundry", False),
    ("J", "HR", False),
    ("K", "Housekeeping", False),
    ("L", "Maintenance", False),
    ("M", "Reporting", False),
    ("N", "Notifications and Integrations", False),
]

PREFIX_TO_LETTER = {
    "platform": "A",
    "tenancy": "A",
    "billing": "A",
    "organization": "B",
    "property": "B",
    "identity": "C",
    "audit": "C",
    "pms": "D",
    "guests": "D",
    "restaurant": "E",
    "inventory": "F",
    "procurement": "G",
    "finance": "H",
    "laundry": "I",
    "hr": "J",
    "operations": "K",
    "reporting": "M",
    "integrations": "N",
    "notifications": "N",
}


def upgrade() -> None:
    values = ", ".join(
        f"('{code}', '{name}', {'true' if core else 'false'})" for code, name, core in MODULES
    )
    op.execute(
        f"INSERT INTO platform.module (code, name, is_core) VALUES {values} ON CONFLICT (code) DO NOTHING"
    )

    cases = " ".join(
        f"WHEN '{prefix}' THEN '{letter}'" for prefix, letter in PREFIX_TO_LETTER.items()
    )
    op.execute(
        f"UPDATE identity.permission SET module_code = CASE split_part(module_code, '.', 1) {cases} ELSE module_code END"
    )

    op.execute(
        "ALTER TABLE identity.permission "
        "ADD CONSTRAINT fk_permission_module FOREIGN KEY (module_code) REFERENCES platform.module (code)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE identity.permission DROP CONSTRAINT IF EXISTS fk_permission_module")
    letters = ", ".join(f"'{code}'" for code, _, _ in MODULES)
    op.execute(f"DELETE FROM platform.module WHERE code IN ({letters})")
