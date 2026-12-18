import { getPermissions, setUnauthorizedHandler } from "./api";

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
