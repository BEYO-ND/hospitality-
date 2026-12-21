import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { Dashboard } from "./Dashboard";

vi.mock("../api/client", () => ({
  api: { GET: vi.fn().mockResolvedValue({ data: ["pms.reservation.read"], error: undefined }) },
}));

vi.mock("../api", () => ({
  getPermissions: vi.fn().mockResolvedValue(["pms.reservation.read"]),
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

test("renders the default page and hides modules without permission", async () => {
  renderWithQuery(<Dashboard session={session} onLogout={() => {}} />);

  // Wait for the permissions query to settle, then verify permission-aware navigation.
  await waitFor(() => expect(screen.queryByRole("button", { name: "Finance" })).not.toBeInTheDocument());
  expect(screen.getByRole("button", { name: "Reservations" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Billing" })).not.toBeInTheDocument();
  expect(screen.getByText(/tenant 11111111/i)).toBeInTheDocument();
  expect(screen.getByText(/membership aaaaaaaa/i)).toBeInTheDocument();
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Dashboard session={session} onLogout={() => {}} />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
