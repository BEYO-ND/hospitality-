import { setupServer } from "msw/node";
import { afterAll, afterEach, beforeAll } from "vitest";
import { openApiHandlers } from "./handlers";

export const server = setupServer(...openApiHandlers());

beforeAll(() => server.listen({ onUnhandledRequest: "bypass" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
