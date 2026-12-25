import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import {
  createPlatformTenant,
  createTenantAdmin,
  grantPlatformAdmin,
  setPlatformAdminStatus,
  updatePlatformTenant,
} from "../api";
import { PlatformAdmin } from "./PlatformAdmin";

vi.mock("../api", () => ({
  listPlatformTenants: vi
    .fn()
    .mockResolvedValue([{ id: "tenant-1", code: "demo", name: "Demo", status: "active", region_code: "eu-west" }]),
  listPlatformAdmins: vi.fn().mockResolvedValue([{ id: "admin-1", user_id: "user-1", status: "active" }]),
  listPlatformUsers: vi.fn().mockResolvedValue([
    { id: "user-1", email: "admin@example.com", display_name: "Admin One", status: "active" },
    { id: "user-2", email: "sam@example.com", display_name: "Sam Guest", status: "active" },
  ]),
  createPlatformTenant: vi
    .fn()
    .mockResolvedValue({ id: "tenant-2", code: "new", name: "New", status: "trial", region_code: "eu-west" }),
  updatePlatformTenant: vi
    .fn()
    .mockResolvedValue({ id: "tenant-1", code: "demo", name: "Renamed", status: "suspended", region_code: "eu-west" }),
  grantPlatformAdmin: vi.fn().mockResolvedValue({ id: "admin-2", user_id: "user-2", status: "active" }),
  setPlatformAdminStatus: vi.fn().mockResolvedValue({ id: "admin-1", user_id: "user-1", status: "suspended" }),
  getPlatformStats: vi.fn().mockResolvedValue({
    users: { total: 7, active: 5 },
    platform_admins: { active: 2 },
    tenants: { trial: 1, active: 1 },
  }),
  createTenantAdmin: vi.fn().mockResolvedValue({
    user_id: "user-2",
    email: "boss@example.com",
    membership_id: "membership-2",
    created_user: true,
    roles: ["role-2"],
  }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("shows platform-wide statistics", async () => {
  renderWithQuery(<PlatformAdmin token="t" />);
  const stats = await screen.findByRole("group", { name: "Platform statistics" });
  const chip = (label: string) => within(stats).getByText(label).parentElement;
  expect(chip("Users")).toHaveTextContent("7");
  expect(chip("Platform admins")).toHaveTextContent("2");
  expect(chip("Tenants")).toHaveTextContent("2");
});

test("lists tenants and admins with readable user names", async () => {
  renderWithQuery(<PlatformAdmin token="t" />);
  expect(await screen.findByText("demo")).toBeInTheDocument();
  expect(await screen.findByText("Admin One (admin@example.com)")).toBeInTheDocument();
});

test("creates and updates a tenant", async () => {
  renderWithQuery(<PlatformAdmin token="t" />);
  await screen.findByText("demo");

  fireEvent.change(screen.getByPlaceholderText("Code"), { target: { value: "new" } });
  fireEvent.change(screen.getAllByPlaceholderText("Name")[0], { target: { value: "New Tenant" } });
  fireEvent.click(screen.getByRole("button", { name: /create tenant/i }));
  await waitFor(() =>
    expect(vi.mocked(createPlatformTenant)).toHaveBeenCalledWith("t", {
      code: "new",
      name: "New Tenant",
      region_code: "eu-west",
      currency_code: "LKR",
      timezone: "UTC",
    }),
  );

  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  fireEvent.change(screen.getAllByPlaceholderText("Name")[1], { target: { value: "Renamed" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Tenant status" }), { target: { value: "suspended" } });
  fireEvent.click(screen.getByRole("button", { name: /update tenant/i }));
  await waitFor(() =>
    expect(vi.mocked(updatePlatformTenant)).toHaveBeenCalledWith("t", "tenant-1", {
      name: "Renamed",
      status: "suspended",
    }),
  );
});

test("creates a tenant administrator for the selected tenant", async () => {
  renderWithQuery(<PlatformAdmin token="t" />);
  await screen.findByText("demo");
  fireEvent.click(screen.getAllByRole("button", { name: /^select$/i })[0]);

  fireEvent.change(await screen.findByPlaceholderText("Email"), { target: { value: "boss@example.com" } });
  fireEvent.change(screen.getByPlaceholderText("Password"), { target: { value: "secret-password" } });
  fireEvent.click(screen.getByRole("button", { name: /create tenant admin/i }));

  await waitFor(() =>
    expect(vi.mocked(createTenantAdmin)).toHaveBeenCalledWith("t", "tenant-1", {
      email: "boss@example.com",
      display_name: "",
      password: "secret-password",
    }),
  );
});

test("grants and suspends a platform admin", async () => {
  renderWithQuery(<PlatformAdmin token="t" />);
  await screen.findByText("Admin One (admin@example.com)");

  const userSelect = await screen.findByLabelText("Select a user to grant platform administration");
  expect(within(userSelect).queryByText(/Admin One/)).not.toBeInTheDocument();
  fireEvent.change(userSelect, { target: { value: "user-2" } });
  fireEvent.click(screen.getByRole("button", { name: /grant platform admin/i }));
  await waitFor(() => expect(vi.mocked(grantPlatformAdmin)).toHaveBeenCalledWith("t", "user-2"));

  fireEvent.click(screen.getByRole("button", { name: /^suspend$/i }));
  await waitFor(() => expect(vi.mocked(setPlatformAdminStatus)).toHaveBeenCalledWith("t", "user-1", "suspended"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<PlatformAdmin token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
