import { act, renderHook } from "@testing-library/react";
import { useHashParam, useHashRoute } from "./use-hash-route";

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

test("the route ignores table query params", () => {
  window.location.hash = "reservations?res-table.q=RSV-A";
  const { result } = renderHook(() => useHashRoute("home"));
  expect(result.current[0]).toBe("reservations");
});

test("reads and writes one hash param while preserving the route", () => {
  window.location.hash = "reservations?other=1";
  const { result } = renderHook(() => useHashParam("tbl.q", ""));
  expect(result.current[0]).toBe("");
  act(() => result.current[1]("RSV-A"));
  expect(window.location.hash).toBe("#reservations?other=1&tbl.q=RSV-A");
  act(() => result.current[1](""));
  expect(window.location.hash).toBe("#reservations?other=1");
});

test("a disabled param never touches the hash", () => {
  window.location.hash = "reports";
  const { result } = renderHook(() => useHashParam("tbl.q", "fallback", false));
  expect(result.current[0]).toBe("fallback");
  act(() => result.current[1]("value"));
  expect(window.location.hash).toBe("#reports");
});

test("reacts to external hash param changes", () => {
  window.location.hash = "reports?a=1";
  const { result } = renderHook(() => useHashParam("a", ""));
  expect(result.current[0]).toBe("1");
  act(() => {
    window.location.hash = "reports?a=2";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  });
  expect(result.current[0]).toBe("2");
});
