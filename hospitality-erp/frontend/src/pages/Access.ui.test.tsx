import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { vi } from "vitest";
import {
  getPermissions,
  getTenantUserStats,
  listAuditLog,
  listInvitations,
  listAllPermissions,
  listMemberships,
  listRoles,
  listTenantSettings,
  setMembershipStatus,
} from "../api";
import { Access } from "./Access";

vi.mock("../api", () => ({
  listRoles: vi.fn(),
  listTenantSettings: vi.fn().mockResolvedValue([]),
  listMemberships: vi.fn(),
  getRole: vi.fn().mockResolvedValue({ id: "r1", code: "property_manager", name: "Property Manager", status: "active", permission_ids: [] }),
  getPermissions: vi
    .fn()
    .mockResolvedValue(["identity.membership.invite", "audit.read", "tenancy.setting.update"]),
  listDepartments: vi.fn().mockResolvedValue([]),
  listInvitations: vi.fn().mockResolvedValue([]),
  listAuditLog: vi.fn().mockResolvedValue([]),
  getTenantUserStats: vi.fn().mockResolvedValue({ total: 1, active: 1, suspended: 0, with_roles: 1 }),
  createRole: vi.fn(),
  setMembershipRoles: vi.fn(),
  inviteMember: vi.fn(),
  revokeInvitation: vi.fn(),
  updateRole: vi.fn(),
  setTenantSetting: vi.fn(),
  setRolePermissions: vi.fn(),
  updateTenantUser: vi.fn(),
  createTenantUser: vi.fn(),
  getTenantUser: vi.fn(),
  listAllPermissions: vi.fn(),
  resetTenantUserPassword: vi.fn(),
  setMembershipStatus: vi.fn().mockResolvedValue({}),
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Access token="t" />
    </QueryClientProvider>,
  );
}

function mockHappyData() {
  vi.mocked(listRoles).mockResolvedValue([{ id: "r1", code: "property_manager", name: "Property Manager", status: "active" }]);
  vi.mocked(listMemberships).mockResolvedValue([
    {
      id: "m1",
      user_id: "u1",
      email: "u1@example.com",
      display_name: "User One",
      status: "active",
      department_id: null,
      job_title: null,
      role_codes: ["property_manager"],
    },
  ]);
  vi.mocked(listTenantSettings).mockResolvedValue([]);
  vi.mocked(listAuditLog).mockResolvedValue([]);
  vi.mocked(listInvitations).mockResolvedValue([]);
  vi.mocked(getPermissions).mockResolvedValue(["identity.membership.invite", "audit.read"]);
  vi.mocked(getTenantUserStats).mockResolvedValue({ total: 1, active: 1, suspended: 0, with_roles: 1, invited: 0, removed: 0 });
}

test("shows a retryable error state for failed roles query instead of empty action", async () => {
  mockHappyData();
  vi.mocked(listRoles).mockRejectedValueOnce(new Error("Roles service down"));
  renderPage();
  expect(await screen.findByText("Roles service down")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  expect(screen.queryByText("No roles yet")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Create the first role below." })).not.toBeInTheDocument();
});

test("shows a retryable error state for failed memberships query", async () => {
  mockHappyData();
  vi.mocked(listMemberships).mockRejectedValueOnce(new Error("Memberships unavailable"));
  renderPage();
  expect(await screen.findByText("Memberships unavailable")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  expect(screen.queryByText("No memberships yet")).not.toBeInTheDocument();
});

test("requires confirmation before suspending a membership", async () => {
  mockHappyData();
  vi.mocked(setMembershipStatus).mockClear();
  renderPage();
  fireEvent.click(await screen.findByRole("button", { name: /^suspend$/i }));
  const dialog = await screen.findByRole("dialog", { name: "Suspend membership?" });
  expect(within(dialog).getByText(/u1@example\.com/)).toBeInTheDocument();
  expect(setMembershipStatus).not.toHaveBeenCalled();
  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  expect(setMembershipStatus).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: /^suspend$/i }));
  fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: /^suspend$/i }));
  await waitFor(() => expect(setMembershipStatus).toHaveBeenCalledWith("t", "m1", "suspended"));
});

test("uses humanized role option labels and shared checkboxes", async () => {
  mockHappyData();
  vi.mocked(listAllPermissions).mockResolvedValueOnce([{ id: "p-owner", code: "owner", module_code: "identity" }]);
  renderPage();
  expect(await screen.findByRole("option", { name: "Property Manager" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Permissions" }));
  expect(await screen.findByRole("checkbox", { name: "owner" })).toHaveAttribute("type", "checkbox");
});
