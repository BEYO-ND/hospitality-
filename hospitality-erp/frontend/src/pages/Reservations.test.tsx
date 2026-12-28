import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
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

beforeEach(() => {
  localStorage.clear();
  window.location.hash = "";
});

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
  await waitFor(() => expect(screen.getByLabelText(/base amount/i)).toHaveValue("55.00"));
});

test("disables creating until the form is valid", () => {
  renderWithQuery(<Reservations token="test-token" />);
  expect(screen.getByRole("button", { name: /^create$/i })).toBeDisabled();
});

test("runs a status action from the detail drawer", async () => {
  renderWithQuery(<Reservations token="test-token" />);
  fireEvent.click(await screen.findByRole("row", { name: /RSV-1/ }));
  fireEvent.click(await screen.findByRole("button", { name: "Check in" }));
  await waitFor(() => expect(vi.mocked(reservationAction)).toHaveBeenCalledWith("test-token", "1", "check-in"));
});

test("confirms destructive status actions", async () => {
  renderWithQuery(<Reservations token="test-token" />);
  fireEvent.click(await screen.findByRole("row", { name: /RSV-1/ }));
  fireEvent.click(await screen.findByRole("button", { name: "Cancel" }));
  expect(vi.mocked(reservationAction)).not.toHaveBeenCalledWith("test-token", "1", "cancel");
  expect(screen.getByText(/cancel RSV-1\?/i)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /yes, continue/i }));
  await waitFor(() => expect(vi.mocked(reservationAction)).toHaveBeenCalledWith("test-token", "1", "cancel"));
});

test("prints the reservation detail", async () => {
  const print = vi.spyOn(window, "print").mockImplementation(() => {});
  try {
    renderWithQuery(<Reservations token="test-token" />);
    fireEvent.click(await screen.findByRole("row", { name: /RSV-1/ }));
    fireEvent.click(await screen.findByRole("button", { name: /^print$/i }));
    await waitFor(() => expect(print).toHaveBeenCalled());
    expect(document.getElementById("print-section")).toHaveTextContent("RSV-1");
  } finally {
    print.mockRestore();
  }
});

test("shows the reservation history timeline in the drawer", async () => {
  renderWithQuery(<Reservations token="test-token" />);
  fireEvent.click(await screen.findByRole("row", { name: /RSV-1/ }));
  expect(await screen.findByText(/status changed/i)).toBeInTheDocument();
  expect(screen.getByText(/confirmed → checked_in/)).toBeInTheDocument();
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Reservations token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});

test("quick create posts a tentative reservation", async () => {
  const { createReservation, listAccommodationCategories, listGuestProfiles, listProperties } = await import("../api");
  vi.mocked(listProperties).mockResolvedValueOnce([
    { id: "p1", code: "GRD", name: "Grand", property_type: "hotel", status: "active" },
  ]);
  vi.mocked(listGuestProfiles).mockResolvedValueOnce([
    {
      id: "g1",
      name: "Ada Guest",
      guest_type: "individual",
      first_name: "Ada",
      last_name: "Guest",
      company_name: null,
      email: "ada@example.com",
      phone: null,
      id_type: null,
      id_number: null,
      date_of_birth: null,
      address: null,
      preferences: null,
      status: "active",
      created_at: null,
      updated_at: null,
    },
  ]);
  vi.mocked(listAccommodationCategories).mockResolvedValueOnce([
    { id: "c1", code: "DLX", name: "Deluxe", category_type: "room", property_id: "p1" },
  ]);
  let resolveCreate: (value: Awaited<ReturnType<typeof createReservation>>) => void = () => {};
  vi.mocked(createReservation).mockReturnValueOnce(
    new Promise((resolve) => {
      resolveCreate = resolve;
    }),
  );

  renderWithQuery(<Reservations token="t" />);
  // Wait for the reference data before interacting with the sheet.
  await screen.findAllByRole("option", { name: /DLX - Deluxe/i });
  fireEvent.click(screen.getByRole("button", { name: /quick create/i }));
  const scope = within(screen.getByRole("dialog"));

  const property = scope.getByLabelText("Property");
  fireEvent.focus(property);
  fireEvent.change(property, { target: { value: "grand" } });
  fireEvent.mouseDown(scope.getByRole("option", { name: /GRD - Grand/i }));

  const guest = scope.getByLabelText("Guest profile");
  fireEvent.focus(guest);
  fireEvent.change(guest, { target: { value: "ada" } });
  fireEvent.mouseDown(scope.getByRole("option", { name: /Ada Guest/i }));

  fireEvent.click(scope.getByRole("button", { name: /next/i }));

  fireEvent.change(scope.getByLabelText("Category"), { target: { value: "c1" } });
  fireEvent.change(scope.getByLabelText("Check-in"), { target: { value: "2027-02-01" } });
  fireEvent.change(scope.getByLabelText("Check-out"), { target: { value: "2027-02-03" } });
  fireEvent.click(scope.getByRole("button", { name: /next/i }));

  expect(scope.getByText("Ada Guest")).toBeInTheDocument();
  fireEvent.click(scope.getByRole("button", { name: /^create$/i }));
  await waitFor(() =>
    expect(vi.mocked(createReservation)).toHaveBeenCalledWith("t", {
      property_id: "p1",
      guest_profile_id: "g1",
      accommodation_category_id: "c1",
      check_in_date: "2027-02-01",
      check_out_date: "2027-02-03",
      status_code: "tentative",
      base_amount: "0",
    }),
  );

  // The optimistic row appears immediately, then is reconciled with the server row.
  expect(await screen.findByText("RSV-...")).toBeInTheDocument();
  resolveCreate({
    id: "new-1",
    code: "RSV-NEW",
    status_code: "tentative",
    check_in_date: "2027-02-01",
    check_out_date: "2027-02-03",
    accommodation_unit_id: null,
    total_amount: "0",
  });
  await waitFor(() => expect(screen.queryByText("RSV-...")).not.toBeInTheDocument());
  // The wizard ends on a success screen naming the created reservation.
  expect(await screen.findByText(/RSV-NEW is booked/i)).toBeInTheDocument();
});

test("morphs the row into the drawer when view transitions are available", async () => {
  const startViewTransition = vi.fn((callback: () => void) => {
    callback();
    return { finished: Promise.resolve() };
  });
  (document as unknown as { startViewTransition: typeof startViewTransition }).startViewTransition =
    startViewTransition;
  try {
    renderWithQuery(<Reservations token="t" />);
    fireEvent.click(await screen.findByRole("row", { name: /RSV-1/ }));
    expect(startViewTransition).toHaveBeenCalledTimes(1);
    expect(await screen.findByText("Reservation")).toBeInTheDocument();
  } finally {
    delete (document as unknown as Record<string, unknown>).startViewTransition;
  }
});

test("opens the reservation drawer from a ?reservation= deep link", async () => {
  window.location.hash = "#reservations?reservation=1";
  try {
    renderWithQuery(<Reservations token="t" />);
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toHaveTextContent("RSV-1");
  } finally {
    window.location.hash = "";
  }
});

test("prefills the guest profile from a ?new=1&guest= deep link", async () => {
  window.location.hash = "#reservations?new=1&guest=g1";
  try {
    const { listGuestProfiles } = await import("../api");
    vi.mocked(listGuestProfiles).mockResolvedValueOnce([
      {
        id: "g1",
        name: "Ada Guest",
        guest_type: "individual",
        first_name: "Ada",
        last_name: "Guest",
        company_name: null,
        email: "ada@example.com",
        phone: null,
        id_type: null,
        id_number: null,
        date_of_birth: null,
        address: null,
        preferences: null,
        status: "active",
        created_at: null,
        updated_at: null,
      },
    ]);
    renderWithQuery(<Reservations token="t" />);
    expect(await screen.findByPlaceholderText("Ada Guest")).toBeInTheDocument();
  } finally {
    window.location.hash = "";
  }
});
