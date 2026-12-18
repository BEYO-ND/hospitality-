#!/usr/bin/env node
// Bundle budget: fails when the built JS exceeds the agreed limits.
import { readdirSync, statSync } from "node:fs";
import { join } from "node:path";

const ASSETS = join(process.cwd(), "dist", "assets");
const MAX_ENTRY_BYTES = 270 * 1024;
const MAX_TOTAL_BYTES = 700 * 1024;

let files;
try {
  files = readdirSync(ASSETS).filter((name) => name.endsWith(".js"));
} catch {
  console.error("dist/assets not found - run `npm run build` first");
  process.exit(1);
}

const sizes = files.map((name) => ({ name, size: statSync(join(ASSETS, name)).size }));
const total = sizes.reduce((sum, file) => sum + file.size, 0);
const entry = sizes.filter((file) => file.name.startsWith("index-")).sort((a, b) => b.size - a.size)[0];

for (const file of sizes.sort((a, b) => b.size - a.size).slice(0, 5)) {
  console.log(`${(file.size / 1024).toFixed(1)} kB  ${file.name}`);
}
console.log(`total JS: ${(total / 1024).toFixed(1)} kB across ${sizes.length} chunk(s)`);

let failed = false;
if (!entry) {
  console.error("no entry chunk (index-*.js) found");
  failed = true;
} else if (entry.size > MAX_ENTRY_BYTES) {
  console.error(`entry chunk ${(entry.size / 1024).toFixed(1)} kB exceeds the ${MAX_ENTRY_BYTES / 1024} kB budget`);
  failed = true;
}
if (total > MAX_TOTAL_BYTES) {
  console.error(`total JS ${(total / 1024).toFixed(1)} kB exceeds the ${MAX_TOTAL_BYTES / 1024} kB budget`);
  failed = true;
}
process.exit(failed ? 1 : 0);
