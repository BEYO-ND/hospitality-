import { useSessionStore } from "./session";

const session = {
  access_token: "token",
  refresh_token: "refresh",
  token_type: "bearer",
  expires_in: 900,
  tenant_id: "tenant",
  membership_id: "membership",
};

test("stores and clears the session", () => {
  useSessionStore.getState().setSession(session);
  expect(useSessionStore.getState().session?.access_token).toBe("token");
  useSessionStore.getState().clear();
  expect(useSessionStore.getState().session).toBeNull();
});

test("persists the session in session storage", () => {
  useSessionStore.getState().setSession(session);
  const stored = sessionStorage.getItem("hospitality-session");
  expect(stored).toContain("token");
  useSessionStore.getState().clear();
});
