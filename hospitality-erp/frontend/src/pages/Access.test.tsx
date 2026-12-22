import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { createRole, inviteMember, setMembershipRoles, setMembershipStatus, updateRole } from "../api";
import { useToastStore } from "../components/ui/toast";
import { Access } from "./Access";

vi.mock("../api", () => ({
  listRoles: vi.fn().mockResolvedValue([{ id: "r1", code: "owner", name: "Owner", status: "active" }]),
  listMemberships: vi
    .fn()
    .mockResolvedValue([
      { id: "m1", user_id: "u1", email: "u1@example.com", display_name: "User One", status: "active" },
    ]),
  createRole: vi.fn().mockResolvedValue({ id: "r2", code: "auditor", name: "Auditor", status: "active" }),
  setMembershipRoles: vi.fn().mockResolvedValue([{ role_id: "r1", status: "active" }]),
  setMembershipStatus: vi.fn().mockResolvedValue({ id: "m1", status: "suspended", revoked_sessions: 1 }),
  updateRole: vi
    .fn()
    .mockResolvedValue({ id: "r1", code: "owner", name: "Owner", description: null, status: "inactive" }),
  inviteMember: vi
    .fn()
    .mockResolvedValue({ invitation_id: "i1", token: "one-time-token", expires_at: "2026-12-25T00:00:00Z" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("renders roles and memberships", async () => {
  renderWithQuery(<Access token="t" />);
  expect((await screen.findAllByText("owner")).length).toBeGreaterThan(0);
  expect(await screen.findByText("u1@example.com")).toBeInTheDocument();
});

test("creates a role", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.change(await screen.findByPlaceholderText("Code"), { target: { value: "auditor" } });
  fireEvent.change(screen.getByPlaceholderText("Name"), { target: { value: "Auditor" } });
  fireEvent.click(screen.getByRole("button", { name: /create role/i }));
  await waitFor(() => expect(vi.mocked(createRole)).toHaveBeenCalledWith("t", { code: "auditor", name: "Auditor" }));
});

test("assigns roles to the selected membership", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  fireEvent.click(await screen.findByRole("checkbox", { name: /owner - owner/i }));
  fireEvent.click(screen.getByRole("button", { name: /save roles/i }));
  await waitFor(() => expect(vi.mocked(setMembershipRoles)).toHaveBeenCalledWith("t", "m1", ["r1"]));
});

test("invites a member and shows the one-time token", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.change(await screen.findByPlaceholderText("Email"), { target: { value: "new@example.com" } });
  fireEvent.click(screen.getByRole("button", { name: /send invitation/i }));
  await waitFor(() =>
    expect(vi.mocked(inviteMember)).toHaveBeenCalledWith("t", { email: "new@example.com", initial_role_id: undefined }),
  );
  expect(await screen.findByText("one-time-token")).toBeInTheDocument();
});

test("shows member emails and deactivates a role", async () => {
  renderWithQuery(<Access token="t" />);
  expect(await screen.findByText("u1@example.com")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /^deactivate$/i }));
  await waitFor(() => expect(vi.mocked(updateRole)).toHaveBeenCalledWith("t", "r1", { status: "inactive" }));
});

test("suspends a membership and can undo it", async () => {
  useToastStore.setState({ toasts: [] });
  renderWithQuery(<Access token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^suspend$/i }));
  await waitFor(() => expect(vi.mocked(setMembershipStatus)).toHaveBeenCalledWith("t", "m1", "suspended"));

  const undo = useToastStore.getState().toasts.at(-1)?.action;
  expect(undo?.label).toBe("Undo");
  act(() => undo?.onClick());
  await waitFor(() => expect(vi.mocked(setMembershipStatus)).toHaveBeenLastCalledWith("t", "m1", "active"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Access token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
