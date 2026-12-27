import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { api } from "../api/client";
import { Dashboard } from "./Dashboard";

vi.mock("../api/client", () => ({
  api: { GET: vi.fn() },
}));

vi.mock("../api", () => ({
  getPermissions: vi.fn().mockResolvedValue(["pms.reservation.read"]),
  listMyTenants: vi.fn().mockResolvedValue([
    {
      tenant_id: "11111111-2222-3333-4444-555555555555",
      tenant_code: "grand",
      tenant_name: "Grand Horizon Hotel",
      membership_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
    },
  ]),
  listProperties: vi.fn().mockResolvedValue([]),
  listReservations: vi.fn().mockResolvedValue([]),
  listGuestProfiles: vi.fn().mockResolvedValue([]),
  listAccommodationCategories: vi.fn().mockResolvedValue([]),
  listAccommodationUnits: vi.fn().mockResolvedValue([]),
  getOccupancyReport: vi.fn().mockResolvedValue([]),
  getRevenueReport: vi.fn().mockResolvedValue([]),
  quoteRate: vi.fn(),
  createReservation: vi.fn(),
  getReservation: vi.fn(),
  getReservationHistory: vi.fn(),
  reservationAction: vi.fn(),
}));

const session = {
  access_token: "token",
  refresh_token: "refresh",
  token_type: "bearer",
  expires_in: 900,
  tenant_id: "11111111-2222-3333-4444-555555555555",
  membership_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
};

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

function mockAccess(permissions: string[] | null, isPlatformAdmin = false) {
  vi.mocked(api.GET).mockImplementation(async (path) => {
    if (path === "/api/v1/me/permissions") {
      return permissions === null
        ? { data: undefined, error: { status: 500, message: "server error" } }
        : { data: permissions, error: undefined };
    }
    if (path === "/api/v1/platform/me") {
      return isPlatformAdmin
        ? { data: { is_platform_admin: true }, error: undefined }
        : { data: undefined, error: { status: 403, message: "forbidden" } };
    }
    return { data: [], error: undefined };
  });
}

beforeEach(() => {
  window.location.hash = "";
  mockAccess(["pms.reservation.read"]);
});

test("renders the default page, hides modules without permission, and shows the workspace name", async () => {
  renderWithQuery(<Dashboard session={session} onLogout={() => {}} />);

  await waitFor(() => expect(screen.queryByRole("button", { name: "Finance" })).not.toBeInTheDocument());
  expect(screen.getByRole("button", { name: "Bookings" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Billing" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Platform Admin" })).not.toBeInTheDocument();
  expect(screen.getAllByText("Grand Horizon Hotel").length).toBeGreaterThan(0);
  expect(screen.getAllByText("grand").length).toBeGreaterThan(0);
  expect(screen.queryByText(/11111111/i)).not.toBeInTheDocument();
  expect(screen.queryByText(/aaaaaaaa/i)).not.toBeInTheDocument();
  const mobileBar = screen.getByRole("navigation", { name: "Primary" });
  expect(mobileBar.querySelectorAll("a")).toHaveLength(3); // Home + Front Desk + Bookings
});

test("fails closed when permissions cannot be loaded", async () => {
  mockAccess(null);
  renderWithQuery(<Dashboard session={session} onLogout={() => {}} />);

  await waitFor(() => expect(screen.queryByRole("button", { name: "Reservations" })).not.toBeInTheDocument());
  expect(screen.getByText(/do not have access/i)).toBeInTheDocument();
  expect(screen.getByRole("navigation", { name: "Primary" }).querySelectorAll("a")).toHaveLength(0);
});

test("only exposes platform administration to platform admins", async () => {
  mockAccess(["pms.reservation.read"], true);
  renderWithQuery(<Dashboard session={session} onLogout={() => {}} />);

  await waitFor(() => expect(screen.getByRole("button", { name: "Platform Admin" })).toBeInTheDocument());
});

test("constrains the main content card on wide screens", async () => {
  renderWithQuery(<Dashboard session={session} onLogout={() => {}} />);
  await waitFor(() => expect(screen.getByRole("button", { name: "Bookings" })).toBeInTheDocument());
  const main = document.getElementById("main-content");
  expect(main?.firstElementChild).toHaveClass("mx-auto", "w-full", "max-w-[1600px]");
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Dashboard session={session} onLogout={() => {}} />);
  await waitFor(() => expect(screen.getByRole("button", { name: "Bookings" })).toBeInTheDocument());
  await expectNoA11yViolations(container);
});
