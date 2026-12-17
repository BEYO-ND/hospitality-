"""Module catalog mapping (R-23 resolved: letter taxonomy).

`platform.module.code` holds the business module letters A-N, and
`identity.permission.module_code` stores the owning module letter. Permission
codes keep their domain prefix for readability; the prefix maps to a module.
"""

MODULE_NAMES: dict[str, str] = {
    "A": "Platform and SaaS",
    "B": "Organization",
    "C": "Identity and Security",
    "D": "PMS",
    "E": "Restaurant and POS",
    "F": "Inventory",
    "G": "Procurement",
    "H": "Finance",
    "I": "Laundry",
    "J": "HR",
    "K": "Housekeeping",
    "L": "Maintenance",
    "M": "Reporting",
    "N": "Notifications and Integrations",
}

# Default owning module per permission-code prefix. `operations` spans K and L;
# the prefix maps to K and a specific permission can be assigned L explicitly.
PERMISSION_PREFIX_MODULE: dict[str, str] = {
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


def module_code_for(permission_or_prefix: str) -> str:
    """Return the module letter for a permission code or its prefix."""
    prefix = permission_or_prefix.split(".", 1)[0]
    return PERMISSION_PREFIX_MODULE.get(prefix, "A")
