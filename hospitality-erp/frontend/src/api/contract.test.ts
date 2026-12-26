import { readFileSync } from "node:fs";
import { resolve } from "node:path";

type OpenApi = {
  paths: Record<string, Record<string, unknown>>;
};

const ROOT = resolve(__dirname, "../../..");
const apiSource = readFileSync(resolve(ROOT, "frontend/src/api.ts"), "utf8");
const spec = JSON.parse(readFileSync(resolve(ROOT, "docs/openapi.json"), "utf8")) as OpenApi;

const METHODS = ["get", "post", "put", "patch", "delete"] as const;

function segments(path: string): string[] {
  return path
    .replace(/^\/api\/v1/, "")
    .split("/")
    .filter(Boolean);
}

/** Normalise a path literal from api.ts into comparable segments. */
function normalizeFrontendPath(raw: string): string[] {
  let path = raw
    .replace(/^\$\{BASE\}/, "/api/v1")
    .replace(/\$\{(?:query|query\.toString\(\)|[^}]*\.toString\(\))\}/g, "")
    .replace(/\$\{[^}]+\}/g, "*")
    .split("?")[0];
  if (!path.startsWith("/api/v1")) {
    path = `/api/v1${path.startsWith("/") ? "" : "/"}${path}`;
  }
  return segments(path).map((part) => (part.endsWith("*") && part !== "*" ? part.slice(0, -1) : part)).filter(Boolean);
}

const openApiCalls = Object.entries(spec.paths).flatMap(([path, operations]) =>
  METHODS.filter((method) => method in operations).map((method) => ({
    method: method.toUpperCase(),
    parts: segments(path).map((part) => (part.startsWith("{") ? "*" : part)),
    label: `${method.toUpperCase()} ${path}`,
  })),
);

/** Extract all request<T>(path, { method }) calls from the hand-written client. */
function frontendCalls(): { method: string; parts: string[]; label: string }[] {
  return apiSource
    .split(/(?=\brequest(?:<[^>]*>)?\()/)
    .slice(1)
    .map((chunk) => {
      const match = /^request(?:<[^>]*>)?\(\s*(`[^`]+`|"[^"]+"|'[^']+')\s*,\s*\{/.exec(chunk);
      if (!match) return null;
      const raw = match[1].slice(1, -1);
      const methodMatch = /\bmethod:\s*"(\w+)"/.exec(chunk.slice(0, 400));
      const method = (methodMatch?.[1] ?? "GET").toUpperCase();
      const parts = normalizeFrontendPath(raw);
      return { method, parts, label: `${method} ${raw}` };
    })
    .filter((call): call is { method: string; parts: string[]; label: string } => call !== null);
}

test("every hand-written api.ts request matches an OpenAPI operation", () => {
  const calls = frontendCalls();
  expect(calls.length).toBeGreaterThan(100);

  const unmatched = calls.filter(
    (call) =>
      !openApiCalls.some(
        (op) =>
          op.method === call.method &&
          op.parts.length === call.parts.length &&
          op.parts.every((part, index) => part === "*" || call.parts[index] === "*" || part === call.parts[index]),
      ),
  );

  expect(unmatched.map((call) => call.label)).toEqual([]);
});
