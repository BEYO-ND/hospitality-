import { ApiError, getPermissions, requestIdOf, setUnauthorizedHandler } from "./api";

test("calls the unauthorized handler on a 401 response", async () => {
  const handler = vi.fn();
  setUnauthorizedHandler(handler);
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("nope", { status: 401 })));
  await expect(getPermissions("token")).rejects.toThrow(/401/);
  expect(handler).toHaveBeenCalledTimes(1);
  setUnauthorizedHandler(null);
  vi.unstubAllGlobals();
});

test("does not call the handler on success", async () => {
  const handler = vi.fn();
  setUnauthorizedHandler(handler);
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response(JSON.stringify(["pms.reservation.read"]), { status: 200 })),
  );
  await expect(getPermissions("token")).resolves.toEqual(["pms.reservation.read"]);
  expect(handler).not.toHaveBeenCalled();
  setUnauthorizedHandler(null);
  vi.unstubAllGlobals();
});

test("exposes the API detail message", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify({ detail: "Unit is blocked for these dates" }), { status: 409 })),
  );
  await expect(getPermissions("token")).rejects.toThrow(/409: Unit is blocked for these dates/);
  vi.unstubAllGlobals();
});

test("reads the unified error envelope", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ code: "conflict", message: "Unit is blocked", request_id: "req-42" }), {
        status: 409,
        headers: { "X-Request-ID": "req-42" },
      }),
    ),
  );
  const error = await getPermissions("token").catch((caught: unknown) => caught);
  expect(error).toBeInstanceOf(ApiError);
  expect((error as ApiError).detail).toBe("Unit is blocked");
  expect((error as ApiError).requestId).toBe("req-42");
  vi.unstubAllGlobals();
});

test("maps envelope validation errors onto field errors", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          code: "validation_error",
          message: "Request validation failed",
          request_id: "req-43",
          errors: [{ loc: ["body", "base_amount"], msg: "must be positive", type: "decimal" }],
        }),
        { status: 422 },
      ),
    ),
  );
  const error = await getPermissions("token").catch((caught: unknown) => caught);
  expect((error as ApiError).fieldErrors).toEqual({ base_amount: "must be positive" });
  vi.unstubAllGlobals();
});

test("maps FastAPI validation details onto field errors", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          detail: [
            { loc: ["body", "check_in_date"], msg: "must be a valid date", type: "date" },
            { loc: ["body", "base_amount"], msg: "must be positive", type: "decimal" },
          ],
        }),
        { status: 422 },
      ),
    ),
  );
  const error = await getPermissions("token").catch((caught: unknown) => caught);
  expect(error).toBeInstanceOf(ApiError);
  expect((error as ApiError).fieldErrors).toEqual({
    check_in_date: "must be a valid date",
    base_amount: "must be positive",
  });
  expect((error as ApiError).message).toContain("check_in_date: must be a valid date");
  vi.unstubAllGlobals();
});

test("captures the request id header for support", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(new Response("boom", { status: 500, headers: { "x-request-id": "req-123" } })),
  );
  const error = await getPermissions("token").catch((caught: unknown) => caught);
  expect(requestIdOf(error)).toBe("req-123");
  vi.unstubAllGlobals();
});
