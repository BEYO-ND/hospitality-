import createClient from "openapi-fetch";
import type { paths } from "./schema";

/**
 * Typed client generated from the committed OpenAPI schema.
 * Pages migrate from the hand-written `../api` calls to this client incrementally.
 */
export const api = createClient<paths>({ baseUrl: "" });
