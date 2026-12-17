#!/usr/bin/env python3
"""Validate the Hospitality ERP documentation package.

Checks:
  1. Every diagram source is non-empty and has a recognizable header.
  2. Diagram IDs are unique and match the planned group counts.
  3. Every source has SVG, PNG and PDF exports.
  4. No orphan exports exist without a source.
  5. Every diagram appears in 09-validation/diagram-inventory.md.
  6. Every Draw.io companion is valid XML rooted at mxfile.

Usage:
    python3 scripts/validate-documentation.py
Exit code 0 means every check passed.
"""
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = [
    "01-architecture",
    "02-uml",
    "03-database",
    "04-business-processes",
    "05-security",
]
EXCLUDED_PARTS = {"node_modules", "smoke-test", "10-exports"}
EXPORT_DIRS = {
    "svg": ROOT / "10-exports/svg",
    "png": ROOT / "10-exports/png",
    "pdf": ROOT / "10-exports/pdf",
}
DRAWIO_DIR = ROOT / "10-exports/drawio"
INVENTORY = ROOT / "09-validation/diagram-inventory.md"
SCHEMA_DIR = ROOT / "03-database/schema-definitions"
DATA_DICTIONARY = ROOT / "03-database/data-dictionary"
SECTION_RE = re.compile(r"^## \d+\. `([a-z_]+\.[a-z_]+)`")
PLANNED_COUNTS = {"A": 10, "B": 17, "C": 15, "D": 34, "E": 15, "F": 15, "G": 10, "H": 10}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
MERMAID_DIRECTIVES = (
    "flowchart",
    "graph",
    "sequenceDiagram",
    "erDiagram",
    "stateDiagram",
    "classDiagram",
    "journey",
    "gantt",
    "pie",
    "mindmap",
    "timeline",
)


def discover_sources():
    found = []
    for dirname in SOURCE_DIRS:
        for pattern in ("*.mmd", "*.puml"):
            for path in (ROOT / dirname).rglob(pattern):
                if EXCLUDED_PARTS & set(path.parts):
                    continue
                found.append(path)
    return sorted(found)


def source_problems(path):
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return ["source is empty"]
    if path.suffix == ".puml":
        if not text.startswith("@startuml"):
            return ["PlantUML source does not start with @startuml"]
        if "@enduml" not in text:
            return ["PlantUML source has no @enduml"]
        return []
    body = "\n".join(line for line in text.splitlines() if not line.strip().startswith("%%"))
    first = body.strip().splitlines()[0].strip() if body.strip() else ""
    if not first.startswith(MERMAID_DIRECTIVES):
        return [f"unrecognized Mermaid header: {first[:40]!r}"]
    return []


def main():
    errors = []
    sources = discover_sources()
    if not sources:
        errors.append("no diagram sources found")

    stems = [p.stem for p in sources]
    duplicates = [stem for stem, count in Counter(stems).items() if count > 1]
    for stem in duplicates:
        errors.append(f"duplicate diagram stem: {stem}")

    inventory_text = INVENTORY.read_text(encoding="utf-8") if INVENTORY.exists() else ""
    if not inventory_text:
        errors.append("diagram inventory missing or empty")

    group_counts = Counter()
    for path in sources:
        diagram_id = path.stem.split("-")[0]
        group = diagram_id[0]
        group_counts[group] += 1
        if len(diagram_id) != 3 or not diagram_id[1:].isdigit():
            errors.append(f"{path.name}: malformed diagram ID {diagram_id!r}")
        for problem in source_problems(path):
            errors.append(f"{path.name}: {problem}")
        for kind, directory in EXPORT_DIRS.items():
            export = directory / f"{path.stem}.{kind}"
            if not export.exists() or export.stat().st_size == 0:
                errors.append(f"{path.stem}: missing {kind.upper()} export")
        if f"| {diagram_id} |" not in inventory_text:
            errors.append(f"{diagram_id}: not listed in diagram inventory")

    for group, planned in PLANNED_COUNTS.items():
        actual = group_counts.get(group, 0)
        if actual != planned:
            errors.append(f"group {group}: expected {planned} sources, found {actual}")

    source_stems = set(stems)
    for kind, directory in EXPORT_DIRS.items():
        for export in sorted(directory.glob(f"*.{kind}")):
            if export.stem not in source_stems:
                errors.append(f"orphan {kind.upper()} export: {export.name}")

    drawio_files = sorted(DRAWIO_DIR.glob("*.drawio"))
    for path in drawio_files:
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            errors.append(f"{path.name}: invalid XML ({exc})")
            continue
        if root.tag != "mxfile":
            errors.append(f"{path.name}: root element is {root.tag!r}, expected 'mxfile'")

    for path in sorted(ROOT.rglob("*.md")):
        if "node_modules" in path.parts or "10-exports" in path.parts:
            continue
        in_fence = False
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for target in LINK_RE.findall(line):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                clean = target.split("#", 1)[0]
                if not clean:
                    continue
                resolved = (path.parent / clean).resolve()
                if not resolved.exists():
                    errors.append(f"{path.relative_to(ROOT)}: broken link {target}")

    expected_entities = set()
    for path in sorted(SCHEMA_DIR.glob("*.md")):
        if path.name.startswith("00-"):
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            match = SECTION_RE.match(line)
            if match:
                expected_entities.add(match.group(1))
    dictionary_files = {p.stem for p in DATA_DICTIONARY.glob("*.md") if p.name != "README.md"}
    for entity in sorted(expected_entities - dictionary_files):
        errors.append(f"data dictionary missing entity file: {entity}.md")
    for entity in sorted(dictionary_files - expected_entities):
        errors.append(f"orphan data dictionary file: {entity}.md")
    index_path = DATA_DICTIONARY / "README.md"
    index_text = index_path.read_text(encoding="utf-8") if index_path.exists() else ""
    if not index_text:
        errors.append("data dictionary index missing or empty")
    for entity in sorted(expected_entities):
        if f"({entity}.md)" not in index_text:
            errors.append(f"data dictionary index does not list {entity}")

    total = len(sources)
    print(f"Sources: {total}")
    print("Groups:  " + "  ".join(f"{g}={group_counts.get(g, 0)}" for g in sorted(PLANNED_COUNTS)))
    print(f"Exports: " + "  ".join(f"{k}={len(list(d.glob('*.' + k)))}" for k, d in EXPORT_DIRS.items()))
    print(f"Draw.io companions: {len(drawio_files)}")
    print(f"Data dictionary entities: {len(expected_entities)}")
    if errors:
        print(f"\nFAILED with {len(errors)} problem(s):")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("\nAll documentation checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
