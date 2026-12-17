#!/usr/bin/env python3
"""Export rendered SVG diagrams to PDF using headless Chrome.

Usage:
    python3 scripts/render-diagrams/export_pdfs.py
    python3 scripts/render-diagrams/export_pdfs.py --only A01 B01

Each SVG is embedded in a minimal HTML page whose @page size matches the
SVG viewBox (96 px per inch), so the PDF page fits the diagram without
cropping. Chrome is the only PDF renderer required by the blueprint
toolchain.
"""
import argparse
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SVG_DIR = ROOT / "10-exports/svg"
PDF_DIR = ROOT / "10-exports/pdf"
TMP_DIR = Path("/tmp/opencode/pdf-html")
CHROME = "/usr/bin/google-chrome"


def svg_dimensions(svg_text):
    root = ET.fromstring(svg_text)
    view_box = root.get("viewBox")
    if view_box:
        parts = re.split(r"[ ,]+", view_box.strip())
        return float(parts[2]), float(parts[3])
    width = root.get("width", "").replace("px", "")
    height = root.get("height", "").replace("px", "")
    return float(width), float(height)


def html_page(svg_text, width_px, height_px):
    inline = re.sub(r"<\?plantuml[^>]*\?>", "", svg_text)
    inline = re.sub(r"<\?xml[^>]*\?>", "", inline)
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  @page {{ size: {width_px / 96:.4f}in {height_px / 96:.4f}in; margin: 0; }}
  html, body {{ margin: 0; padding: 0; background: #ffffff; }}
  svg {{ display: block; width: 100%; height: 100%; }}
</style>
</head>
<body>
{inline}
</body>
</html>
"""


def export_one(svg_path):
    pdf_path = PDF_DIR / (svg_path.stem + ".pdf")
    svg_text = svg_path.read_text(encoding="utf-8")
    width_px, height_px = svg_dimensions(svg_text)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    html_path = TMP_DIR / (svg_path.stem + ".html")
    html_path.write_text(html_page(svg_text, width_px, height_px), encoding="utf-8")
    result = subprocess.run(
        [
            CHROME,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not pdf_path.exists():
        return False, result.stderr.strip().splitlines()[-1] if result.stderr.strip() else "unknown error"
    return True, ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Diagram IDs or stems, e.g. A01 B02")
    args = parser.parse_args()

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    svg_files = sorted(SVG_DIR.glob("*.svg"))
    if args.only:
        wanted = set(args.only)
        svg_files = [p for p in svg_files if p.stem.split("-")[0] in wanted or p.stem in wanted]

    ok = 0
    failed = []
    for svg_path in svg_files:
        success, error = export_one(svg_path)
        if success:
            ok += 1
            print(f"OK   {svg_path.stem}")
        else:
            failed.append((svg_path.stem, error))
            print(f"FAIL {svg_path.stem}: {error}")

    print(f"\nExported: {ok}  Failed: {len(failed)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
