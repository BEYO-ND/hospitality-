import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { listReservations, reservationAction } from "../api";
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
  getReservation: vi.fn().mockResolvedValue({
    id: "1",
    code: "RSV-1",
    status_code: "confirmed",
    check_in_date: "2027-01-01",
    check_out_date: "2027-01-03",
    accommodation_unit_id: null,
    total_amount: "100.0000",
  }),
  reservationAction: vi.fn().mockResolvedValue({}),
  getReservationHistory: vi.fn().mockResolvedValue([
    {
      id: "h1",
      change_type: "status_changed",
      from_values: { status: "confirmed" },
      to_values: { status: "checked_in" },
      old_status_code: "confirmed",
      new_status_code: "checked_in",
      reason: null,
      changed_at: "2026-12-18T10:00:00Z",
      changed_by: "user-1",
    },
  ]),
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

beforeEach(() => localStorage.clear());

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

test("restores an autosaved draft", async () => {
  localStorage.setItem(
    "reservation-draft",
    JSON.stringify({ property_id: "11111111-1111-1111-1111-111111111111", base_amount: "55" }),
  );
  renderWithQuery(<Reservations token="test-token" />);
  await waitFor(() => expect(screen.getByLabelText(/base amount/i)).toHaveValue("55"));
});

test("disables creating until the form is valid", () => {
  renderWithQuery(<Reservations token="test-token" />);
  expect(screen.getByRole("button", { name: /^create$/i })).toBeDisabled();
});

test("runs a status action from the detail drawer", async () => {
  renderWithQuery(<Reservations token="test-token" />);
  fireEvent.click(await screen.findByRole("row", { name: /RSV-1/ }));
  fireEvent.click(await screen.findByRole("button", { name: "Check in" }));
  await waitFor(() =>
    expect(vi.mocked(reservationAction)).toHaveBeenCalledWith("test-token", "1", "check-in"),
  );
});

test("shows the reservation history timeline in the drawer", async () => {
  renderWithQuery(<Reservations token="test-token" />);
  fireEvent.click(await screen.findByRole("row", { name: /RSV-1/ }));
  expect(await screen.findByText(/status changed/i)).toBeInTheDocument();
  expect(screen.getByText(/confirmed → checked_in/)).toBeInTheDocument();
});
