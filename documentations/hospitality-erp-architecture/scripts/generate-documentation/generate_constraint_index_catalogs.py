#!/usr/bin/env python3
"""Generate consolidated constraint and index catalogs from the logical models.

Every `## N. `schema.entity`` section's **Constraints:** and **Indexes:** lines
are collected into:
  03-database/constraints/constraint-catalog.md
  03-database/indexes/index-catalog.md

Usage:
    python3 scripts/generate-documentation/generate_constraint_index_catalogs.py
"""
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "03-database/schema-definitions"
CONSTRAINT_OUT = ROOT / "03-database/constraints/constraint-catalog.md"
INDEX_OUT = ROOT / "03-database/indexes/index-catalog.md"
SECTION_RE = re.compile(r"^## \d+\. `([a-z_]+\.[a-z_]+)`")
DOC_ID_RE = re.compile(r"^\*\*Document ID:\*\* (DB-\d+)")


def collect():
    constraints = OrderedDict()
    indexes = OrderedDict()
    for path in sorted(SCHEMA_DIR.glob("*.md")):
        if path.name.startswith("00-"):
            continue
        doc_id = "DB-??"
        entity = None
        for line in path.read_text(encoding="utf-8").splitlines():
            match = DOC_ID_RE.match(line)
            if match:
                doc_id = match.group(1)
                continue
            match = SECTION_RE.match(line)
            if match:
                entity = match.group(1)
                continue
            if entity is None:
                continue
            if line.startswith("**Constraints:**"):
                constraints.setdefault(entity, []).append((doc_id, line[len("**Constraints:**"):].strip()))
            elif line.startswith("**Indexes:**"):
                indexes.setdefault(entity, []).append((doc_id, line[len("**Indexes:**"):].strip()))
    return constraints, indexes


def write_catalog(path, title, doc_id, intro, entries):
    lines = [f"# {title}", "", f"**Document ID:** {doc_id}", f"**Status:** Generated from the logical models. Do not edit by hand; run `python3 scripts/generate-documentation/generate_constraint_index_catalogs.py`.", "", intro, ""]
    total = sum(len(v) for v in entries.values())
    lines.append(f"Entities with entries: **{len(entries)}** · Total entries: **{total}**")
    lines.append("")
    for entity, rows in entries.items():
        lines.append(f"## `{entity}`")
        lines.append("")
        for source, text in rows:
            lines.append(f"- _{source}_: {text}")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    constraints, indexes = collect()
    write_catalog(
        CONSTRAINT_OUT,
        "Constraint Catalog",
        "DD-01",
        "Every constraint declared in the logical models, grouped by entity. Names are the stable logical identifiers used before physical DDL is written.",
        constraints,
    )
    write_catalog(
        INDEX_OUT,
        "Index Catalog",
        "DD-02",
        "Every index declared in the logical models, grouped by entity. Primary keys are implied by the PK column in each logical model.",
        indexes,
    )
    print(f"Constraint catalog: {sum(len(v) for v in constraints.values())} entries across {len(constraints)} entities")
    print(f"Index catalog: {sum(len(v) for v in indexes.values())} entries across {len(indexes)} entities")
    return 0


if __name__ == "__main__":
    sys.exit(main())
