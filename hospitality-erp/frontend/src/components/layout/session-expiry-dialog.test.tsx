import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { vi } from "vitest";
import { refreshSession } from "../../api";
import { SessionExpiryDialog } from "./session-expiry-dialog";

vi.mock("../../api", () => ({
  refreshSession: vi.fn().mockResolvedValue({
    access_token: "new-token",
    refresh_token: "new-refresh",
    token_type: "bearer",
    expires_in: 900,
    tenant_id: "t1",
    membership_id: "m1",
  }),
}));

const session = {
  access_token: "old-token",
  refresh_token: "refresh-1",
  token_type: "bearer",
  expires_in: 900,
  tenant_id: "t1",
  membership_id: "m1",
};

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

const inSeconds = (seconds: number) => Math.floor(Date.now() / 1000) + seconds;

test("stays closed while the session has time left", () => {
  renderWithQuery(
    <SessionExpiryDialog expiresAt={inSeconds(600)} session={session} onRefreshed={() => {}} onSignOut={() => {}} />,
  );
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});

test("prompts before expiry and refreshes the session", async () => {
  localStorage.setItem("hospitality-last-tenant", "demo");
  const onRefreshed = vi.fn();
  renderWithQuery(
    <SessionExpiryDialog expiresAt={inSeconds(30)} session={session} onRefreshed={onRefreshed} onSignOut={() => {}} />,
  );
  expect(screen.getByRole("dialog")).toBeInTheDocument();
  expect(screen.getByText(/you will be signed out in/i)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /stay signed in/i }));
  await waitFor(() => expect(vi.mocked(refreshSession)).toHaveBeenCalledWith("refresh-1", "demo"));
  await waitFor(() => expect(onRefreshed).toHaveBeenCalledWith(expect.objectContaining({ access_token: "new-token" })));
  localStorage.clear();
});

test("offers signing out immediately", () => {
  const onSignOut = vi.fn();
  renderWithQuery(
    <SessionExpiryDialog expiresAt={inSeconds(10)} session={session} onRefreshed={() => {}} onSignOut={onSignOut} />,
  );
  fireEvent.click(screen.getByRole("button", { name: /sign out now/i }));
  expect(onSignOut).toHaveBeenCalledTimes(1);
});
