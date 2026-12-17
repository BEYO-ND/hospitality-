#!/usr/bin/env python3
"""Generate per-entity data dictionary files from the logical models.

Each `## N. `schema.entity`` section in 03-database/schema-definitions/*.md
becomes 03-database/data-dictionary/<schema>.<entity>.md with its column
table, FKs, constraints, indexes, relationships and business rules.

Also writes 03-database/data-dictionary/README.md as the index.

Usage:
    python3 scripts/generate-documentation/generate_data_dictionary.py
"""
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "03-database/schema-definitions"
OUT_DIR = ROOT / "03-database/data-dictionary"
SECTION_RE = re.compile(r"^## \d+\. `([a-z_]+\.[a-z_]+)`")
DOC_ID_RE = re.compile(r"^\*\*Document ID:\*\* (DB-\d+)")
ERD_RE = re.compile(r"ERD (C\d+)")
COLUMN_RE = re.compile(r"^\| `([^`]+)` \|")


def parse_sections(path):
    text = path.read_text(encoding="utf-8")
    doc_id = "DB-??"
    erd_id = ""
    for line in text.splitlines():
        match = DOC_ID_RE.match(line)
        if match:
            doc_id = match.group(1)
        match = ERD_RE.search(line)
        if match and not erd_id:
            erd_id = match.group(1)
    sections = []
    current = None
    for line in text.splitlines():
        match = SECTION_RE.match(line)
        if match:
            if current:
                sections.append(current)
            current = {"entity": match.group(1), "lines": []}
            continue
        if line.startswith("## "):
            if current:
                sections.append(current)
                current = None
            continue
        if current is not None:
            if line.strip() == "---":
                sections.append(current)
                current = None
                continue
            current["lines"].append(line)
    if current:
        sections.append(current)
    return doc_id, erd_id, sections


def render_entity(entity, doc_id, erd_id, source_name, lines):
    columns = []
    extras = []
    for line in lines:
        match = COLUMN_RE.match(line)
        if match:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) >= 4:
                column = cells[0].strip("`")
                if column in ("Column",) or set(column) <= {"-"}:
                    continue
                columns.append((column, cells[1], cells[2], "|".join(cells[3:]).strip()))
            continue
        for label in ("**Owner:**", "**FKs:**", "**Constraints:**", "**Indexes:**", "**Relationships:**", "**Business rules:**"):
            if line.startswith(label):
                extras.append(line)
                break
    schema = entity.split(".")[0]
    body = [
        f"# `{entity}`",
        "",
        f"**Source:** `03-database/schema-definitions/{source_name}` ({doc_id}{', ERD ' + erd_id if erd_id else ''})",
        f"**Schema:** `{schema}`",
        "",
        "| Column | Type | Required | Notes |",
        "|---|---|---|---|",
    ]
    for column, column_type, required, notes in columns:
        body.append(f"| `{column}` | {column_type} | {required} | {notes} |")
    if extras:
        body.append("")
        body.extend(extras)
    body.append("")
    return "\n".join(body)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index = OrderedDict()
    total = 0
    for path in sorted(SCHEMA_DIR.glob("*.md")):
        if path.name.startswith("00-"):
            continue
        doc_id, erd_id, sections = parse_sections(path)
        for section in sections:
            entity = section["entity"]
            content = render_entity(entity, doc_id, erd_id, path.name, section["lines"])
            out_path = OUT_DIR / f"{entity}.md"
            out_path.write_text(content, encoding="utf-8")
            schema = entity.split(".")[0]
            index.setdefault(schema, []).append(entity)
            total += 1
    lines = [
        "# Data Dictionary Index",
        "",
        "**Document ID:** DD-00",
        "**Status:** Generated from the logical models. Do not edit by hand; run `python3 scripts/generate-documentation/generate_data_dictionary.py`.",
        "",
        f"Entities: **{total}**",
        "",
    ]
    for schema in sorted(index):
        lines.append(f"## `{schema}`")
        lines.append("")
        for entity in sorted(index[schema]):
            lines.append(f"- [`{entity}`]({entity}.md)")
        lines.append("")
    (OUT_DIR / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Generated {total} entity data dictionary files across {len(index)} schemas in {OUT_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
