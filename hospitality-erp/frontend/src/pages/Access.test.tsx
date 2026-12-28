import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import {
  createRole,
  createTenantUser,
  inviteMember,
  listMemberships,
  setMembershipRoles,
  setMembershipStatus,
  setRolePermissions,
  revokeInvitation,
  setTenantSetting,
  updateRole,
  updateTenantUser,
} from "../api";
import { useToastStore } from "../components/ui/toast";
import { Access } from "./Access";

vi.mock("../api", () => ({
  listRoles: vi.fn().mockResolvedValue([{ id: "r1", code: "owner", name: "Owner", status: "active" }]),
  listMemberships: vi.fn().mockResolvedValue([
    {
      id: "m1",
      user_id: "u1",
      email: "u1@example.com",
      display_name: "User One",
      status: "active",
      department_id: null,
      job_title: null,
      role_codes: ["owner"],
    },
  ]),
  getPermissions: vi
    .fn()
    .mockResolvedValue([
      "audit.read",
      "property.department.read",
      "identity.membership.invite",
      "tenancy.setting.update",
    ]),
  listDepartments: vi.fn().mockResolvedValue([{ id: "d1", property_id: "p1", code: "FO", name: "Front Office" }]),
  listAuditLog: vi.fn().mockResolvedValue([
    {
      id: "a1",
      action_code: "identity.user.created",
      resource_type: "user",
      resource_id: null,
      actor_id: "u1",
      performed_at: "2026-12-22T10:00:00Z",
      result: "success",
      details: null,
    },
  ]),
  createRole: vi.fn().mockResolvedValue({ id: "r2", code: "auditor", name: "Auditor", status: "active" }),
  setMembershipRoles: vi.fn().mockResolvedValue([{ role_id: "r1", status: "active" }]),
  setMembershipStatus: vi.fn().mockResolvedValue({ id: "m1", status: "suspended", revoked_sessions: 1 }),
  updateRole: vi
    .fn()
    .mockResolvedValue({ id: "r1", code: "owner", name: "Owner", description: null, status: "inactive" }),
  getTenantUserStats: vi
    .fn()
    .mockResolvedValue({ total: 1, active: 1, invited: 0, suspended: 0, removed: 0, with_roles: 1 }),
  listInvitations: vi.fn().mockResolvedValue([
    {
      id: "i1",
      email: "invited@example.com",
      status: "pending",
      expires_at: "2026-12-30T00:00:00Z",
      created_at: "2026-12-23T00:00:00Z",
    },
  ]),
  revokeInvitation: vi.fn().mockResolvedValue({ id: "i1", status: "revoked" }),
  listTenantSettings: vi.fn().mockResolvedValue([{ key: "theme", value: { mode: "dark" }, version: 1 }]),
  setTenantSetting: vi.fn().mockResolvedValue({ key: "theme", value: { mode: "light" }, version: 2 }),
  getRole: vi.fn().mockResolvedValue({
    id: "r1",
    code: "owner",
    name: "Owner",
    status: "active",
    permission_ids: [],
  }),
  listAllPermissions: vi.fn().mockResolvedValue([
    { id: "perm-1", code: "identity.role.read", module_code: "N" },
    { id: "perm-2", code: "identity.role.update", module_code: "N" },
  ]),
  setRolePermissions: vi.fn().mockResolvedValue({ role_id: "r1", permission_ids: ["perm-2"] }),
  getTenantUser: vi.fn().mockResolvedValue({
    membership_id: "m1",
    user_id: "u1",
    email: "u1@example.com",
    display_name: "User One",
    status: "active",
    department_id: "d1",
    job_title: "Manager",
    roles: ["r1"],
  }),
  updateTenantUser: vi.fn().mockResolvedValue({ user_id: "u1", display_name: "Renamed" }),
  createTenantUser: vi
    .fn()
    .mockResolvedValue({ user_id: "u2", email: "new@example.com", membership_id: "m2", roles: ["r1"] }),
  resetTenantUserPassword: vi.fn().mockResolvedValue({ revoked_sessions: 1, must_change_password: true }),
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

test("creates a user with a department and job title", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.change(await screen.findByLabelText("User email"), { target: { value: "dept@example.com" } });
  fireEvent.change(screen.getByLabelText("Initial password"), { target: { value: "secret-password" } });
  fireEvent.change(await screen.findByLabelText("Department"), { target: { value: "d1" } });
  fireEvent.change(screen.getByLabelText("Job title"), { target: { value: "Manager" } });
  fireEvent.click(screen.getByRole("button", { name: /create user/i }));

  await waitFor(() =>
    expect(vi.mocked(createTenantUser)).toHaveBeenCalledWith("t", {
      email: "dept@example.com",
      display_name: "",
      password: "secret-password",
      role_ids: [],
      department_id: "d1",
      job_title: "Manager",
    }),
  );
});

test("edits a tenant setting", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
  fireEvent.change(screen.getAllByLabelText("Value")[0], { target: { value: "light" } });
  fireEvent.click(screen.getByRole("button", { name: "Save setting" }));
  await waitFor(() => expect(vi.mocked(setTenantSetting)).toHaveBeenCalledWith("t", "theme", { mode: "light" }));
});

test("revokes a pending invitation", async () => {
  renderWithQuery(<Access token="t" />);
  expect(await screen.findByText("invited@example.com")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Revoke" }));
  await waitFor(() => expect(vi.mocked(revokeInvitation)).toHaveBeenCalledWith("t", "i1"));
});

test("edits the permissions of a role", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: "Permissions" }));
  fireEvent.click(await screen.findByRole("checkbox", { name: "identity.role.update" }));
  fireEvent.click(screen.getByRole("button", { name: "Save permissions" }));
  await waitFor(() => expect(vi.mocked(setRolePermissions)).toHaveBeenCalledWith("t", "r1", ["perm-2"]));
});

test("opens a user detail drawer and saves the name", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: "Details" }));
  const drawer = await screen.findByRole("dialog");
  expect(await within(drawer).findByText("u1@example.com")).toBeInTheDocument();
  fireEvent.change(within(drawer).getByLabelText("Name"), { target: { value: "Renamed" } });
  fireEvent.click(within(drawer).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(vi.mocked(updateTenantUser)).toHaveBeenCalledWith("t", "m1", { display_name: "Renamed" }));
});

test("shows the tenant activity history with a readable actor name", async () => {
  renderWithQuery(<Access token="t" />);
  const activity = await screen.findByRole("table", { name: "Activity" });
  expect(await within(activity).findByText("identity.user.created")).toBeInTheDocument();
  expect(await within(activity).findByText("User One")).toBeInTheDocument();
});

test("creates a role", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.change(await screen.findByLabelText("Role code"), { target: { value: "auditor" } });
  fireEvent.change(screen.getByLabelText("Role name"), { target: { value: "Auditor" } });
  fireEvent.click(screen.getByRole("button", { name: /create role/i }));
  await waitFor(() => expect(vi.mocked(createRole)).toHaveBeenCalledWith("t", { code: "auditor", name: "Auditor" }));
});

test("assigns roles to the selected membership", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  fireEvent.click((await screen.findAllByRole("checkbox", { name: /owner - owner/i }))[0]);
  fireEvent.click(screen.getByRole("button", { name: /save roles/i }));
  await waitFor(() => expect(vi.mocked(setMembershipRoles)).toHaveBeenCalledWith("t", "m1", ["r1"]));
});

test("invites a member and shows the one-time token", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.change(await screen.findByLabelText("Invite email"), { target: { value: "new@example.com" } });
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

test("filters members by role", async () => {
  vi.mocked(listMemberships).mockResolvedValueOnce([
    {
      id: "m1",
      user_id: "u1",
      email: "u1@example.com",
      display_name: "User One",
      status: "active",
      department_id: null,
      job_title: null,
      role_codes: ["owner"],
    },
    {
      id: "m2",
      user_id: "u2",
      email: "u2@example.com",
      display_name: "User Two",
      status: "active",
      department_id: null,
      job_title: null,
      role_codes: ["auditor"],
    },
  ]);
  renderWithQuery(<Access token="t" />);
  expect(await screen.findByText("u2@example.com")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /roles: owner/i }));
  expect(screen.queryByText("u2@example.com")).not.toBeInTheDocument();
  expect(screen.getByText("u1@example.com")).toBeInTheDocument();
});

test("creates a tenant user with roles", async () => {
  renderWithQuery(<Access token="t" />);
  fireEvent.change(await screen.findByLabelText("User email"), { target: { value: "new@example.com" } });
  fireEvent.change(screen.getByLabelText("User name"), { target: { value: "New User" } });
  fireEvent.change(screen.getByLabelText("Initial password"), { target: { value: "secret-password" } });
  fireEvent.click(screen.getByRole("checkbox", { name: /owner - owner/i }));
  fireEvent.click(screen.getByRole("button", { name: /create user/i }));

  await waitFor(() =>
    expect(vi.mocked(createTenantUser)).toHaveBeenCalledWith("t", {
      email: "new@example.com",
      display_name: "New User",
      password: "secret-password",
      role_ids: ["r1"],
    }),
  );
});

test("suspends a membership and can undo it", async () => {
  useToastStore.setState({ toasts: [] });
  renderWithQuery(<Access token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^suspend$/i }));
  const dialog = await screen.findByRole("dialog", { name: "Suspend membership?" });
  expect(dialog).toHaveTextContent("u1@example.com");
  await waitFor(() => expect(vi.mocked(setMembershipStatus)).not.toHaveBeenCalled());
  fireEvent.click(within(dialog).getByRole("button", { name: /^suspend$/i }));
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
