#!/usr/bin/env python3
"""Flag awaited database lookups inside for-loops (N+1 query smells).

Usage: scripts/audit-n-plus-one.py [root]   (default: backend/app)

This is a heuristic: it reports loops containing an awaited `.execute()`,
`.get()`, `.scalar()`, `.scalars()` or `.flush()`. Each hit needs a human
decision (batch it, or explain why it is per-item by design).
"""
import ast
import sys
from pathlib import Path

ROOT = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[1] / "backend" / "app"
)
ATTRS = {"execute", "get", "scalar", "scalars", "flush"}


def awaited_lookups(node: ast.For) -> list[str]:
    hits = []
    for call in [n for n in ast.walk(node) if isinstance(n, ast.Call)]:
        if not (isinstance(call.func, ast.Attribute) and call.func.attr in ATTRS):
            continue
        if any(isinstance(parent, ast.Await) and parent.value is call for parent in ast.walk(node)):
            hits.append(call.func.attr)
    return hits


def main() -> int:
    count = 0
    for path in sorted(ROOT.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for child in ast.walk(node):
                if isinstance(child, ast.For):
                    hits = awaited_lookups(child)
                    if hits:
                        count += 1
                        print(f"{path}:{child.lineno} in {node.name} -> {hits}")
    print(f"\n{count} loop(s) with awaited lookups")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
