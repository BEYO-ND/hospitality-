import { act, renderHook } from "@testing-library/react";
import { useHashRoute } from "./use-hash-route";

afterEach(() => {
  window.location.hash = "";
});

test("reads the hash with a fallback and navigates", () => {
  const { result } = renderHook(() => useHashRoute("reservations"));
  expect(result.current[0]).toBe("reservations");

  act(() => result.current[1]("folio"));
  expect(result.current[0]).toBe("folio");
  expect(window.location.hash).toBe("#folio");
});

test("reacts to external hash changes", () => {
  const { result } = renderHook(() => useHashRoute("reservations"));
  act(() => {
    window.location.hash = "reports";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
  expect(result.current[0]).toBe("reports");
});
