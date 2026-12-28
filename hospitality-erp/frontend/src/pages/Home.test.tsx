import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { listProperties, listReservations, reservationAction } from "../api";
import { Home } from "./Home";

vi.mock("../api", () => {
  // The app uses the local calendar day; compute it inside the hoisted factory.
  const now = new Date();
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  return {
    listProperties: vi
      .fn()
      .mockResolvedValue([{ id: "p1", code: "GRD", name: "Grand Hotel", property_type: "hotel", status: "active" }]),
    listAccommodationUnits: vi.fn().mockResolvedValue([{ id: "u1" }, { id: "u2" }]),
    listReservations: vi.fn().mockResolvedValue([
      {
        id: "r1",
        code: "RSV-1",
        status_code: "checked_in",
        check_in_date: "2026-01-02",
        check_out_date: today,
        accommodation_unit_id: "u1",
        total_amount: "100.0000",
      },
      {
        id: "r2",
        code: "RSV-2",
        status_code: "confirmed",
        check_in_date: today,
        check_out_date: "2026-01-09",
        accommodation_unit_id: null,
        total_amount: "200.0000",
      },
    ]),
    getOccupancyReport: vi.fn().mockResolvedValue([{ property_id: "p1", stay_date: today, rooms_occupied: 1 }]),
    getRevenueReport: vi
      .fn()
      .mockResolvedValue([{ property_id: "p1", business_date: today, line_type: "room_charge", amount: "100.0000" }]),
    reservationAction: vi.fn().mockResolvedValue({}),
    requestIdOf: vi.fn().mockReturnValue(undefined),
  };
});

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("renders the KPIs from the reports", async () => {
  renderWithQuery(<Home token="t" />);
  // 1 occupied room of 2 units (the hint is static; the value itself counts up).
  expect(await screen.findByText("1 of 2 rooms")).toBeInTheDocument();
  expect(screen.getByText("Reservations staying now")).toBeInTheDocument();
});

test("shows revenue mix shares in the analytics legend", async () => {
  renderWithQuery(<Home token="t" />);
  expect((await screen.findAllByText("100.0%")).length).toBeGreaterThan(0);
});

test("one-click check-in calls the reservation action when permitted", async () => {
  renderWithQuery(<Home token="t" canCheckIn canCheckOut />);
  const button = await screen.findByRole("button", { name: "Check in RSV-2" });
  fireEvent.click(button);
  await waitFor(() => expect(vi.mocked(reservationAction)).toHaveBeenCalledWith("t", "r2", "check-in"));
});

test("hides quick check-in and check-out actions for read-only roles", async () => {
  renderWithQuery(<Home token="t" />);
  await screen.findByText("Reservations staying now");
  expect(screen.queryByRole("button", { name: /check in rsv/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /check out rsv/i })).not.toBeInTheDocument();
});

test("exposes the dashboard widget customize control", async () => {
  renderWithQuery(<Home token="t" />);
  expect(await screen.findByText("Customize dashboard widgets")).toBeInTheDocument();
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Home token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});

test("shows query errors instead of setup banners and a zeroed board", async () => {
  vi.mocked(listProperties).mockRejectedValueOnce(new Error("Properties offline"));
  vi.mocked(listReservations).mockRejectedValueOnce(new Error("Reservations offline"));
  renderWithQuery(<Home token="t" />);

  expect(await screen.findByText("Properties offline")).toBeInTheDocument();
  expect(await screen.findByText("Reservations offline")).toBeInTheDocument();
  expect(screen.queryByText("Set up your property to get started")).not.toBeInTheDocument();
  expect(screen.queryByText("Nothing today.")).not.toBeInTheDocument();
});
