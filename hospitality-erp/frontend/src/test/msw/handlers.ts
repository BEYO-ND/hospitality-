import { http, HttpResponse, type HttpHandler } from "msw";
import spec from "../../../../docs/openapi.json";

type Schema = {
  type?: string;
  format?: string;
  $ref?: string;
  properties?: Record<string, Schema>;
  items?: Schema;
};

type Operation = {
  responses?: Record<string, { content?: Record<string, { schema?: Schema }> }>;
};

const METHODS = ["get", "post", "put", "patch", "delete"] as const;

/** Small deterministic example value for a schema (refs become empty objects). */
export function mockFromSchema(schema?: Schema): unknown {
  if (!schema) {
    return null;
  }
  if (schema.$ref) {
    return {};
  }
  if (schema.type === "array") {
    return [];
  }
  if (schema.type === "object" || schema.properties) {
    return {};
  }
  if (schema.type === "string") {
    if (schema.format === "uuid") {
      return "00000000-0000-0000-0000-000000000000";
    }
    if (schema.format === "date") {
      return "2026-01-01";
    }
    if (schema.format === "date-time") {
      return "2026-01-01T00:00:00Z";
    }
    return "string";
  }
  if (schema.type === "integer" || schema.type === "number") {
    return 0;
  }
  if (schema.type === "boolean") {
    return false;
  }
  return null;
}

function responseSchema(operation: Operation): Schema | undefined {
  const success = operation.responses?.["200"] ?? operation.responses?.["201"];
  return success?.content?.["application/json"]?.schema;
}

/**
 * MSW handlers for every operation in the committed OpenAPI schema.
 * Path parameters become MSW parameters; responses are minimal typed examples.
 */
export function openApiHandlers(): HttpHandler[] {
  const handlers: HttpHandler[] = [];
  const paths = spec.paths as unknown as Record<string, Record<string, Operation>>;
  for (const [path, operations] of Object.entries(paths)) {
    const mswPath = path.replace(/\{([^}]+)\}/g, ":$1");
    for (const method of METHODS) {
      const operation = operations[method];
      if (!operation) {
        continue;
      }
      const body = mockFromSchema(responseSchema(operation));
      const resolve = () =>
        body === null ? new HttpResponse(null, { status: 204 }) : HttpResponse.json(body as never);
      handlers.push(http[method](mswPath, resolve));
    }
  }
  return handlers;
}
