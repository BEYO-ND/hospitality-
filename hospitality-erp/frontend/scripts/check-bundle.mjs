#!/usr/bin/env node
// Per-route bundle budgets: fails when any chunk exceeds its budget and writes
// a markdown report to the CI job summary when running in GitHub Actions.
import { appendFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";

const ASSETS = join(process.cwd(), "dist", "assets");

// Budgets in bytes. The entry carries React, React Query, Zustand and the shell;
// every lazy route chunk gets the same cap so one page cannot balloon silently.
// Total sums every lazy chunk (no session loads them all), so it is a ceiling on
// the whole build, not on the initial download. Measured after lazy-loading the
// shell overlays: entry 249.8 kB (80.5 kB gzip), largest route 107.3 kB,
// 644.0 kB across 46 chunks (zod 58.7 kB + react-hook-form 23.9 kB only in
// Reservations; react-dom 130.8 kB; react-query 45.3 kB).
const ENTRY_BUDGET = 300 * 1024;
const ROUTE_BUDGET = 120 * 1024;
const TOTAL_BUDGET = 700 * 1024;

let files;
try {
  files = readdirSync(ASSETS).filter((name) => name.endsWith(".js"));
} catch {
  console.error("dist/assets not found - run `npm run build` first");
  process.exit(1);
}

const sizes = files.map((name) => ({ name, size: statSync(join(ASSETS, name)).size }));
const total = sizes.reduce((sum, file) => sum + file.size, 0);

const results = sizes
  .map((file) => {
    const isEntry = file.name.startsWith("index-");
    const budget = isEntry ? ENTRY_BUDGET : ROUTE_BUDGET;
    return { ...file, kind: isEntry ? "entry" : "route", budget, ok: file.size <= budget };
  })
  .sort((a, b) => b.size - a.size);

const totalOk = total <= TOTAL_BUDGET;
const failed = results.filter((file) => !file.ok);

const kB = (bytes) => `${(bytes / 1024).toFixed(1)} kB`;

console.log(`${"chunk".padEnd(34)} ${"size".padStart(10)} ${"budget".padStart(10)}`);
for (const file of results) {
  console.log(
    `${file.name.padEnd(34)} ${kB(file.size).padStart(10)} ${kB(file.budget).padStart(10)} ${file.ok ? "" : "OVER"}`,
  );
}
console.log(`total JS: ${kB(total)} across ${sizes.length} chunk(s) (budget ${kB(TOTAL_BUDGET)})`);

for (const file of failed) {
  console.error(`${file.kind} chunk ${file.name} ${kB(file.size)} exceeds its ${kB(file.budget)} budget`);
}
if (!totalOk) {
  console.error(`total JS ${kB(total)} exceeds the ${kB(TOTAL_BUDGET)} budget`);
}

// Markdown report for the CI job summary.
if (process.env.GITHUB_STEP_SUMMARY) {
  const lines = [
    "### Frontend bundle report",
    "",
    "| Chunk | Kind | Size | Budget | Status |",
    "|---|---|---:|---:|---|",
    ...results.map(
      (file) =>
        `| \`${file.name}\` | ${file.kind} | ${kB(file.size)} | ${kB(file.budget)} | ${file.ok ? "ok" : "**over**"} |`,
    ),
    `| **Total** | | **${kB(total)}** | ${kB(TOTAL_BUDGET)} | ${totalOk ? "ok" : "**over**"} |`,
    "",
  ];
  appendFileSync(process.env.GITHUB_STEP_SUMMARY, lines.join("\n"));
}

process.exit(failed.length > 0 || !totalOk ? 1 : 0);
