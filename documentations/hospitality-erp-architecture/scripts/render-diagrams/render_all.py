#!/usr/bin/env python3
"""Render every diagram source into 10-exports/svg and 10-exports/png.

Usage:
    python3 scripts/render-diagrams/render_all.py
    python3 scripts/render-diagrams/render_all.py --only A01 B02

Sources are discovered in the documentation category folders only.
Node modules, smoke-test fixtures and exports are excluded.
"""
import argparse
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MMDC = ROOT / "scripts/render-diagrams/node_modules/.bin/mmdc"
PLANTUML = ROOT / "scripts/render-diagrams/plantuml.jar"
SVG_DIR = ROOT / "10-exports/svg"
PNG_DIR = ROOT / "10-exports/png"
LOG = ROOT / "09-validation/render-log.md"
SEARCH_DIRS = [
    "01-architecture",
    "02-uml",
    "03-database",
    "04-business-processes",
    "05-security",
]


def discover_sources():
    found = []
    for dirname in SEARCH_DIRS:
        folder = ROOT / dirname
        if not folder.exists():
            continue
        for path in sorted(folder.rglob("*")):
            if path.suffix.lower() in (".mmd", ".puml"):
                found.append(path)
    return found


def run(cmd, env=None):
    result = subprocess.run(
        [str(part) for part in cmd],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stderr.strip(), file=sys.stderr)
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", default=[], help="Render only these diagram IDs")
    args = parser.parse_args()

    for folder in (SVG_DIR, PNG_DIR, LOG.parent):
        folder.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env.setdefault("PUPPETEER_EXECUTABLE_PATH", "/usr/bin/google-chrome")

    sources = discover_sources()
    if args.only:
        wanted = set(args.only)
        sources = [
            p for p in sources
            if p.stem.split("-")[0] in wanted or p.name in wanted
        ]

    rendered, failed = [], []
    for src in sources:
        name = src.stem
        ok = True
        if src.suffix.lower() == ".mmd":
            ok &= run([MMDC, "-i", src, "-o", SVG_DIR / f"{name}.svg"], env)
            ok &= run([MMDC, "-i", src, "-o", PNG_DIR / f"{name}.png", "-s", "2"], env)
        else:
            ok &= run(["java", "-jar", PLANTUML, "-tsvg", "-o", SVG_DIR, src])
            ok &= run(["java", "-jar", PLANTUML, "-tpng", "-o", PNG_DIR, src])
        (rendered if ok else failed).append(name)
        print(f"{'OK  ' if ok else 'FAIL'} {name}")

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Render Log",
        "",
        f"Last run: {stamp}",
        "",
        f"Sources selected: {len(sources)}",
        f"Rendered successfully: {len(rendered)}",
        f"Failed: {len(failed)}",
        "",
        "## Successful",
        "",
    ]
    lines += [f"- `{name}`" for name in rendered] or ["- none"]
    lines += ["", "## Failed", ""]
    lines += [f"- `{name}`" for name in failed] or ["- none"]
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nRendered: {len(rendered)}  Failed: {len(failed)}  Log: {LOG.relative_to(ROOT)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
