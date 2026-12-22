#!/usr/bin/env node
/**
 * Fail on high/critical npm advisories, except explicitly accepted ones.
 * Runs `npm audit --omit=dev --json` itself so CI and humans share one check.
 */
import { execSync } from "node:child_process";

// package name -> why the advisory is accepted (kept short and reviewed).
const ALLOWED = new Map([
  [
    "zod",
    "GHSA-mrhx-c7xc-m3w5: fix requires zod 4 (breaking); the app never validates untrusted oversized collections",
  ],
]);

let raw;
try {
  raw = execSync("npm audit --omit=dev --json", { encoding: "utf8" });
} catch (error) {
  raw = error.stdout ?? "{}";
}

const report = JSON.parse(raw);
const blocking = [];
for (const [name, vulnerability] of Object.entries(report.vulnerabilities ?? {})) {
  if (!["high", "critical"].includes(vulnerability.severity)) {
    continue;
  }
  if (ALLOWED.has(name)) {
    continue;
  }
  const reasons = (vulnerability.via ?? [])
    .map((item) => (typeof item === "string" ? item : (item.title ?? item.url ?? "advisory")))
    .join("; ");
  blocking.push(`${name} (${vulnerability.severity}): ${reasons}`);
}

if (blocking.length > 0) {
  console.error("Blocking npm vulnerabilities:\n" + blocking.map((line) => `  - ${line}`).join("\n"));
  process.exit(1);
}

const accepted = Object.keys(report.vulnerabilities ?? {}).filter((name) => ALLOWED.has(name));
console.log(
  `No unallowlisted high/critical npm vulnerabilities.${accepted.length ? ` Accepted: ${accepted.join(", ")}` : ""}`,
);
