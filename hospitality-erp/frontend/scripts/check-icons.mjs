#!/usr/bin/env node
// Lucide audit: every icon import comes from the package root, and icons the
// app never imports stay out of the bundle (tree-shaking works).
import { readdirSync, readFileSync, statSync } from "node:fs";
import { extname, join } from "node:path";

const SRC = join(process.cwd(), "src");
const ASSETS = join(process.cwd(), "dist", "assets");

// Well-known icons the app does not use: if any appears in the bundle, the
// whole library leaked in.
const PROBES = ["Anchor", "Zap", "Airplane", "Camera", "Rocket", "Umbrella", "Snowflake", "Guitar"];

function walk(directory) {
  return readdirSync(directory).flatMap((name) => {
    const path = join(directory, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

const imported = new Set();
const deepImports = [];

for (const file of walk(SRC).filter((path) => [".ts", ".tsx"].includes(extname(path)))) {
  const text = readFileSync(file, "utf8");
  const re = /import\s*\{([^}]+)\}\s*from\s*"lucide-react(\/[^"]*)?"/g;
  for (const match of text.matchAll(re)) {
    if (match[2]) {
      deepImports.push(`${file} -> lucide-react${match[2]}`);
    }
    for (const specifier of match[1].split(",")) {
      const name = specifier
        .trim()
        .replace(/^type\s+/, "")
        .split(/\s+as\s+/)[0];
      if (name) {
        imported.add(name);
      }
    }
  }
}

if (deepImports.length > 0) {
  console.error("Deep lucide-react imports bypass tree-shaking:");
  for (const line of deepImports) {
    console.error(`  ${line}`);
  }
  process.exit(1);
}

let dist;
try {
  dist = readdirSync(ASSETS)
    .filter((name) => name.endsWith(".js"))
    .map((name) => readFileSync(join(ASSETS, name), "utf8"))
    .join("");
} catch {
  console.error("dist/assets not found - run `npm run build` first");
  process.exit(1);
}

const leaks = PROBES.filter((name) => !imported.has(name) && dist.includes(`"${name}"`));

console.log(`lucide icons imported in src: ${imported.size}`);
console.log(`probe icons absent from the bundle: ${PROBES.length - leaks.length}/${PROBES.length}`);

if (leaks.length > 0) {
  console.error(`Unused icons found in the bundle: ${leaks.join(", ")}`);
  process.exit(1);
}
