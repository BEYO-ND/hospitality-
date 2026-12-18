import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { listReservations } from "../api";
import { Reservations } from "./Reservations";

vi.mock("../api", () => ({
  listReservations: vi.fn().mockResolvedValue([
    {
      id: "1",
      code: "RSV-1",
      status_code: "confirmed",
      check_in_date: "2027-01-01",
      check_out_date: "2027-01-03",
      accommodation_unit_id: null,
      total_amount: "100.0000",
    },
  ]),
  createReservation: vi.fn(),
  listGuestProfiles: vi.fn().mockResolvedValue([]),
  listProperties: vi.fn().mockResolvedValue([]),
  listAccommodationCategories: vi.fn().mockResolvedValue([]),
  listAccommodationUnits: vi.fn().mockResolvedValue([]),
  quoteRate: vi.fn().mockResolvedValue({ nightly_amount: "150.0000", nights: 2, total: "300.0000" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("renders reservations returned by the api", async () => {
  renderWithQuery(<Reservations token="test-token" />);
  const row = await screen.findByRole("row", { name: /RSV-1/ });
  expect(row).toHaveTextContent("confirmed");
  expect(row).toHaveTextContent("100.00");
});

test("shows an empty state when there are no reservations", async () => {
  vi.mocked(listReservations).mockResolvedValueOnce([]);
  renderWithQuery(<Reservations token="test-token" />);
  expect(await screen.findByText(/no reservations yet/i)).toBeInTheDocument();
});
