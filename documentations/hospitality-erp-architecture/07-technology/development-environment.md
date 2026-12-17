# Development Environment — Verified

**Document ID:** TECH-03
**Last verified:** 2026-12-15 by actually executing the commands below.
**Scope:** The local documentation/diagram toolchain only. No application runtime is installed.

---

## 1. Host

| Item | Value |
|---|---|
| Kernel | `Linux Mantis 7.0.0-34-generic #34~24.04.1-Ubuntu SMP PREEMPT_DYNAMIC x86_64` |
| Distribution | Ubuntu 24.10 (Oracular Oriole), codename `oracular` |
| Architecture | `x86_64` |
| Package manager | `apt` (not used so far) |
| Documentation root | `documentations/hospitality-erp-architecture/` |

## 2. Base tools (pre-installed, versions verified)

| Tool | Command | Version |
|---|---|---|
| Node.js | `node --version` | `v20.16.0` |
| npm | `npm --version` | `9.2.0` |
| Python | `python3 --version` | `3.12.7` |
| Git | `git --version` | `2.45.2` (the workspace is a GitHub-backed repository; commits and pushes are required from 2026-12-17 by R-24) |
| Java | `java -version` | OpenJDK `21.0.12.1` |
| Graphviz | `dot -V` | `2.43.0` |
| Pandoc | `pandoc --version` | `3.1.3` |
| Chrome | `google-chrome --version` | `154.0.8037.57` |

## 3. Local renderers (installed inside the documentation root)

| Renderer | Location | Version | Used for |
|---|---|---|---|
| Mermaid CLI | `scripts/render-diagrams/node_modules/.bin/mmdc` | `11.12.0` | Groups A, C, D, G, H |
| PlantUML | `scripts/render-diagrams/plantuml.jar` | `1.2026.10` | Groups B, E, F |

Install commands actually used:

```bash
PUPPETEER_SKIP_DOWNLOAD=true npm install --prefix scripts/render-diagrams @mermaid-js/mermaid-cli@11.12.0
curl -fsSL -o scripts/render-diagrams/plantuml.jar \
  https://github.com/plantuml/plantuml/releases/download/v1.2026.10/plantuml-1.2026.10.jar
```

**Why Mermaid CLI is pinned to 11.12.0:** the newest release (12.2.0) requires Node `>=22.13.0`; it rendered successfully but produced engine warnings. Version 11.12.0 declares support for `^18.19 || >=20.0`, matching the installed Node 20.16.0.

`PUPPETEER_SKIP_DOWNLOAD=true` avoided a duplicate Chromium download because system Chrome is already present. No global npm packages were installed.

## 4. Verified render commands

Run from the documentation root:

```bash
export PUPPETEER_EXECUTABLE_PATH=/usr/bin/google-chrome

# Mermaid → SVG
./scripts/render-diagrams/node_modules/.bin/mmdc \
  -i <source.mmd> -o <output.svg>

# PlantUML → SVG (writes next to the source by default)
java -jar scripts/render-diagrams/plantuml.jar -tsvg <source.puml>
```

`scripts/render-diagrams/render_all.py` invokes these commands, moves generated SVGs into `10-exports/svg/`, and produces PNG previews in `10-exports/png/`. `scripts/render-diagrams/export_pdfs.py` exports every SVG to `10-exports/pdf/`.

## 5. Smoke test (passed)

Sources kept for repeatability:

- `scripts/render-diagrams/smoke-test/smoke.mmd`
- `scripts/render-diagrams/smoke-test/smoke.puml`

Actual result:

```
mmdc version: 11.12.0
-rw-rw-r-- 1 dulshan dulshan 10951 ... _smoke_mmd.svg
-rw-rw-r-- 1 dulshan dulshan  1784 ... _smoke_puml.svg
```

Generated smoke SVGs were removed after verification; only the sources remain as fixtures.

## 6. Known warnings — not failures

| Warning | Cause | Action |
|---|---|---|
| `npm WARN EBADENGINE` | Seen only with the initially installed Mermaid CLI 12.2.0 | Resolved by pinning 11.12.0 |
| `puppeteer@23.11.1 deprecated` | Pinned CLI uses an older Puppeteer | Accepted: local, dev-only renderer |
| `npm audit`: 13 vulnerabilities (2 low, 11 high) | Transitive dependencies of the local renderer | Do **not** run `npm audit fix --force`; this toolchain is not part of the application runtime |
| `Slow network is detected... Fallback font will be used` from Chrome | Local KaTeX font files loading over `file://` | Harmless; SVG output was created and is valid |

## 7. Explicitly not installed

- Global npm packages
- Additional OS packages via `apt`
- Draw.io desktop app — the free web app at `https://app.diagrams.net` is used for the five editable diagrams
- Nothing: Git commits and pushes are now required (R-24)
- Any application runtime, database or cloud tooling
