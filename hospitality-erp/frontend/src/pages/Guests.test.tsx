import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { beforeEach, vi } from "vitest";
import {
  createGuestProfile,
  findDuplicateGuests,
  getGuestProfile,
  getPermissions,
  listGuestProfiles,
  updateGuestProfile,
  type GuestProfile360,
  type GuestProfileRow,
} from "../api";
import { Guests } from "./Guests";

vi.mock("../api", () => ({
  listGuestProfiles: vi.fn(),
  findDuplicateGuests: vi.fn(),
  createGuestProfile: vi.fn(),
  getGuestProfile: vi.fn(),
  updateGuestProfile: vi.fn(),
  getPermissions: vi.fn(),
  requestIdOf: vi.fn(() => undefined),
}));

const ada: GuestProfileRow = {
  id: "guest-ada",
  guest_type: "individual",
  name: "Ada Guest",
  first_name: "Ada",
  last_name: "Guest",
  company_name: null,
  email: "ada@example.com",
  phone: "+44 7700 900123",
  id_type: "passport",
  id_number: "P123456",
  date_of_birth: "1990-05-05",
  address: {
    street: "12 King Street",
    city: "London",
    postal_code: "SW1A 1AA",
    country: "UK",
    region: "Greater London",
  },
  preferences: {
    vip: true,
    language: "English",
    dietary: "Vegetarian",
    notes: "High floor",
    loyalty_tier: "gold",
  },
  status: "active",
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
};

const acme: GuestProfileRow = {
  id: "guest-acme",
  guest_type: "company",
  name: "Acme Travel",
  first_name: null,
  last_name: null,
  company_name: "Acme Travel",
  email: "bookings@acme.example",
  phone: null,
  id_type: null,
  id_number: null,
  date_of_birth: null,
  address: null,
  preferences: null,
  status: "active",
  created_at: null,
  updated_at: null,
};

const cara: GuestProfileRow = {
  id: "guest-cara",
  guest_type: "individual",
  name: "Cara New",
  first_name: "Cara",
  last_name: "New",
  company_name: null,
  email: "cara@example.com",
  phone: null,
  id_type: "passport",
  id_number: "X999",
  date_of_birth: null,
  address: { city: "Paris" },
  preferences: { vip: true, language: "French" },
  status: "active",
  created_at: null,
  updated_at: null,
};

function build360(profile: GuestProfileRow): GuestProfile360 {
  return {
    profile,
    can_view_reservations: true,
    can_view_folios: true,
    summary: {
      reservations_count: 3,
      completed_stays: 1,
      upcoming_stays: 1,
      open_folios: 1,
      outstanding_balance: "120.0000",
      processed_refunds_total: "50.0000",
    },
    reservations: [
      {
        id: "res-1",
        code: "RES-100",
        status_code: "checked_out",
        property_id: "prop-1",
        property_code: "GRD",
        property_name: "Grand Horizon",
        check_in_date: "2026-11-01",
        check_out_date: "2026-11-03",
        total_amount: "300.0000",
      },
      {
        id: "res-2",
        code: "RES-200",
        status_code: "confirmed",
        property_id: "prop-1",
        property_code: "GRD",
        property_name: "Grand Horizon",
        check_in_date: "2027-01-05",
        check_out_date: "2027-01-07",
        total_amount: "320.0000",
      },
    ],
    folios: [
      {
        id: "folio-1",
        code: "FOL-100",
        status: "open",
        reservation_id: "res-2",
        reservation_code: "RES-200",
        property_id: "prop-1",
        property_code: "GRD",
        property_name: "Grand Horizon",
        balance: "120.0000",
        opened_at: "2026-12-20T10:00:00Z",
        closed_at: null,
      },
    ],
    refunds: [
      {
        id: "refund-1",
        folio_id: "folio-1",
        folio_code: "FOL-100",
        amount: "50.0000",
        reason: "Service recovery",
        status: "processed",
        created_at: "2026-12-21T10:00:00Z",
        processed_at: "2026-12-21T12:00:00Z",
        finance_reference: "FIN-1",
      },
    ],
    deposits: [
      {
        id: "dep-1",
        folio_id: "folio-1",
        folio_code: "FOL-100",
        amount: "80.0000",
        method: "cash",
        status: "held",
        received_at: "2026-12-19T09:00:00Z",
        reference: "DEP-1",
        deposit_policy_code: "STD",
      },
    ],
  };
}

const emptySummary360 = (profile: GuestProfileRow): GuestProfile360 => ({
  profile,
  can_view_reservations: false,
  can_view_folios: false,
  summary: {
    reservations_count: 0,
    completed_stays: 0,
    upcoming_stays: 0,
    open_folios: 0,
    outstanding_balance: "0.0000",
    processed_refunds_total: "0.0000",
  },
  reservations: [],
  folios: [],
  refunds: [],
  deposits: [],
});

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

let currentAda: GuestProfileRow;

beforeEach(() => {
  vi.clearAllMocks();
  localStorage.clear();
  window.location.hash = "#guests";
  currentAda = ada;
  vi.mocked(getPermissions).mockResolvedValue([
    "guests.profile.read",
    "guests.profile.create",
    "guests.profile.update",
  ]);
  vi.mocked(listGuestProfiles).mockResolvedValue([ada, acme]);
  vi.mocked(findDuplicateGuests).mockResolvedValue([]);
  vi.mocked(getGuestProfile).mockImplementation(async (_token, id) => {
    if (id === "guest-ada") {
      return build360(currentAda);
    }
    if (id === "guest-cara") {
      return {
        ...build360(cara),
        can_view_reservations: false,
        can_view_folios: false,
        reservations: [],
        folios: [],
        refunds: [],
        deposits: [],
      };
    }
    return build360(acme);
  });
  vi.mocked(createGuestProfile).mockResolvedValue(cara);
  vi.mocked(updateGuestProfile).mockImplementation(async (_token, _id, body) => {
    currentAda = {
      ...currentAda,
      ...body,
      first_name: body.first_name === undefined ? currentAda.first_name : body.first_name,
      last_name: body.last_name === undefined ? currentAda.last_name : body.last_name,
      phone: body.phone === undefined ? currentAda.phone : body.phone,
      preferences: body.preferences === undefined ? currentAda.preferences : body.preferences,
      address: body.address === undefined ? currentAda.address : body.address,
    };
    return currentAda;
  });
});

test("shows guests with human-readable details and filters", async () => {
  renderWithQuery(<Guests token="t" />);

  const row = await screen.findByRole("row", { name: /Ada Guest/ });
  expect(row).toHaveTextContent("ada@example.com");
  expect(row).toHaveTextContent("+44 7700 900123");
  expect(within(row).getByText("VIP")).toBeInTheDocument();
  const companyRow = screen.getByRole("row", { name: /Acme Travel/ });
  expect(companyRow).toHaveTextContent("Company");
  expect(companyRow).toHaveTextContent("bookings@acme.example");

  fireEvent.click(screen.getByRole("button", { name: /Type: Company/i }));
  expect(screen.queryByRole("row", { name: /Ada Guest/ })).not.toBeInTheDocument();
  expect(screen.getByRole("row", { name: /Acme Travel/ })).toBeInTheDocument();
});

test("opens the guest 360 view with stays, folios, refunds and deposits", async () => {
  renderWithQuery(<Guests token="t" />);

  fireEvent.click(await screen.findByRole("row", { name: /Ada Guest/ }));
  const drawer = await screen.findByRole("dialog", { name: "Guest profile" });
  expect(await within(drawer).findByText("High floor")).toBeInTheDocument();
  expect(within(drawer).getByText("ada@example.com")).toBeInTheDocument();
  expect(within(drawer).getByText("+44 7700 900123")).toBeInTheDocument();
  expect(within(drawer).getByText("Passport · P123456")).toBeInTheDocument();
  expect(within(drawer).getByText(/12 King Street/)).toBeInTheDocument();
  expect(within(drawer).getByText("Vegetarian")).toBeInTheDocument();
  expect(within(drawer).getByText("1 completed · 1 upcoming")).toBeInTheDocument();
  expect(within(drawer).getByText("1 open folios")).toBeInTheDocument();
  expect(within(drawer).getByText("RES-100")).toBeInTheDocument();
  expect(within(drawer).getByText("Service recovery")).toBeInTheDocument();
  expect(within(drawer).getAllByText((_, el) => el?.textContent?.replace(/\s/g, " ").includes("80.00") ?? false).length).toBeGreaterThan(0);
  const folioLinks = within(drawer).getAllByRole("link", { name: "Open folio FOL-100" });
  expect(folioLinks).toHaveLength(3);
  for (const link of folioLinks) {
    expect(link).toHaveAttribute("href", "#folio?folio=folio-1");
  }
  expect(within(drawer).queryByText("guest-ada")).not.toBeInTheDocument();
  expect(within(drawer).queryByText("res-1")).not.toBeInTheDocument();
  expect(window.location.hash).toContain("guest=guest-ada");
});

test("gates create, edit and 360 sections by permission", async () => {
  vi.mocked(getPermissions).mockResolvedValue(["guests.profile.read"]);
  vi.mocked(getGuestProfile).mockResolvedValue(emptySummary360(ada));

  renderWithQuery(<Guests token="t" />);
  const row = await screen.findByRole("row", { name: /Ada Guest/ });
  expect(screen.queryByRole("button", { name: /new guest/i })).not.toBeInTheDocument();

  fireEvent.click(row);
  const drawer = await screen.findByRole("dialog", { name: "Guest profile" });
  await within(drawer).findByText("ada@example.com");
  expect(within(drawer).queryByRole("button", { name: /edit profile/i })).not.toBeInTheDocument();
  expect(within(drawer).queryByText("Stays")).not.toBeInTheDocument();
  expect(within(drawer).queryByText("Folios")).not.toBeInTheDocument();
  expect(within(drawer).queryByText("Refunds")).not.toBeInTheDocument();
  expect(within(drawer).queryByText("Deposits")).not.toBeInTheDocument();
});

test("creates a guest with guided fields and opens the new profile", async () => {
  renderWithQuery(<Guests token="t" />);
  await screen.findByRole("row", { name: /Ada Guest/ });
  fireEvent.click(screen.getByRole("button", { name: /new guest/i }));
  const dialog = await screen.findByRole("dialog", { name: "New guest" });

  fireEvent.change(within(dialog).getByLabelText(/first name/i), { target: { value: "Cara" } });
  fireEvent.change(within(dialog).getByLabelText(/last name/i), { target: { value: "New" } });
  fireEvent.change(within(dialog).getByLabelText(/^email/i), { target: { value: "cara@example.com" } });
  fireEvent.change(within(dialog).getByLabelText(/document type/i), { target: { value: "passport" } });
  fireEvent.change(within(dialog).getByLabelText(/document number/i), { target: { value: "X999" } });
  fireEvent.change(within(dialog).getByLabelText(/city/i), { target: { value: "Paris" } });
  fireEvent.click(within(dialog).getByLabelText(/vip guest/i));
  fireEvent.change(within(dialog).getByLabelText(/preferred language/i), { target: { value: "French" } });
  fireEvent.click(within(dialog).getByRole("button", { name: /^save guest$/i }));

  await waitFor(() =>
    expect(vi.mocked(createGuestProfile)).toHaveBeenCalledWith("t", {
      guest_type: "individual",
      first_name: "Cara",
      last_name: "New",
      company_name: null,
      email: "cara@example.com",
      phone: null,
      id_type: "passport",
      id_number: "X999",
      date_of_birth: null,
      address: { city: "Paris" },
      preferences: { vip: true, language: "French" },
    }),
  );

  expect(await screen.findByText("Guest profile")).toBeInTheDocument();
  expect(await screen.findByRole("heading", { name: "Guest profile" })).toBeInTheDocument();
  expect(await screen.findByText("Cara New")).toBeInTheDocument();
  expect(screen.queryByRole("dialog", { name: "New guest" })).not.toBeInTheDocument();
});

test("supports company guests and validates required fields, email, document pairing and dates", async () => {
  renderWithQuery(<Guests token="t" />);
  await screen.findByRole("row", { name: /Ada Guest/ });
  fireEvent.click(screen.getByRole("button", { name: /new guest/i }));
  const dialog = await screen.findByRole("dialog", { name: "New guest" });

  fireEvent.click(within(dialog).getByRole("button", { name: /^save guest$/i }));
  expect(await within(dialog).findAllByText("Required")).toHaveLength(2);
  expect(vi.mocked(createGuestProfile)).not.toHaveBeenCalled();

  fireEvent.change(within(dialog).getByLabelText(/first name/i), { target: { value: "Cara" } });
  fireEvent.change(within(dialog).getByLabelText(/last name/i), { target: { value: "New" } });
  fireEvent.change(within(dialog).getByLabelText(/^email/i), { target: { value: "not-an-email" } });
  fireEvent.change(within(dialog).getByLabelText(/document number/i), { target: { value: "X999" } });
  fireEvent.change(within(dialog).getByLabelText(/date of birth/i), { target: { value: "2999-01-01" } });
  fireEvent.click(within(dialog).getByRole("button", { name: /^save guest$/i }));
  expect(await within(dialog).findByText("Enter a valid email address")).toBeInTheDocument();
  expect(await within(dialog).findByText("Choose the document type")).toBeInTheDocument();
  expect(await within(dialog).findByText("Date of birth cannot be in the future")).toBeInTheDocument();
  expect(vi.mocked(createGuestProfile)).not.toHaveBeenCalled();

  fireEvent.change(within(dialog).getByLabelText(/guest type/i), { target: { value: "company" } });
  expect(within(dialog).queryByLabelText(/first name/i)).not.toBeInTheDocument();
  expect(await within(dialog).findByLabelText(/company name/i)).toBeInTheDocument();
});

test("warns about duplicate guests and can open the existing profile", async () => {
  vi.mocked(findDuplicateGuests).mockResolvedValue([
    {
      id: "guest-ada",
      name: "Ada Guest",
      guest_type: "individual",
      email: "ada@example.com",
      phone: "+44 7700 900123",
      id_type: "passport",
      id_number: "P123456",
      status: "active",
      match_reasons: ["email", "phone"],
    },
  ]);

  renderWithQuery(<Guests token="t" />);
  await screen.findByRole("row", { name: /Ada Guest/ });
  fireEvent.click(screen.getByRole("button", { name: /new guest/i }));
  const dialog = await screen.findByRole("dialog", { name: "New guest" });

  fireEvent.change(within(dialog).getByLabelText(/^email/i), { target: { value: "ada@example.com" } });
  await waitFor(() => expect(within(dialog).getByText("Possible duplicate guests")).toBeInTheDocument(), {
    timeout: 3000,
  });
  expect(within(dialog).getByText("Ada Guest")).toBeInTheDocument();
  expect(within(dialog).getByText(/Email matches · Phone matches/)).toBeInTheDocument();
  expect(within(dialog).getByText(/different person/i)).toBeInTheDocument();

  fireEvent.click(within(dialog).getByRole("button", { name: "Open existing" }));
  const confirm = await screen.findByRole("dialog", { name: "Open Ada Guest instead?" });
  fireEvent.click(within(confirm).getByRole("button", { name: "Discard and open" }));

  await waitFor(() => expect(screen.queryByRole("dialog", { name: "New guest" })).not.toBeInTheDocument());
  expect(vi.mocked(createGuestProfile)).not.toHaveBeenCalled();
  const drawer = await screen.findByRole("dialog", { name: "Guest profile" });
  expect(await within(drawer).findByText("High floor")).toBeInTheDocument();
});

test("edits a guest, preserves unknown fields and confirms discard", async () => {
  renderWithQuery(<Guests token="t" />);
  fireEvent.click(await screen.findByRole("row", { name: /Ada Guest/ }));
  const drawer = await screen.findByRole("dialog", { name: "Guest profile" });
  await within(drawer).findByText("High floor");

  fireEvent.click(within(drawer).getByRole("button", { name: "Edit profile" }));
  const dialog = await screen.findByRole("dialog", { name: "Edit guest" });
  expect(within(dialog).getByLabelText(/^phone/i)).toHaveValue("+44 7700 900123");
  fireEvent.change(within(dialog).getByLabelText(/^phone/i), { target: { value: "+44 7700 900456" } });

  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  const confirm = await screen.findByRole("dialog", { name: "Discard changes?" });
  fireEvent.click(within(confirm).getByRole("button", { name: "Cancel" }));
  expect(screen.getByRole("dialog", { name: "Edit guest" })).toBeInTheDocument();

  fireEvent.change(within(dialog).getByLabelText(/^phone/i), { target: { value: "+44 7700 900456" } });
  fireEvent.change(within(dialog).getByLabelText(/notes/i), { target: { value: "Late checkout" } });
  fireEvent.click(within(dialog).getByRole("button", { name: /^save guest$/i }));

  await waitFor(() =>
    expect(vi.mocked(updateGuestProfile)).toHaveBeenCalledWith("t", "guest-ada", {
      guest_type: "individual",
      first_name: "Ada",
      last_name: "Guest",
      company_name: null,
      email: "ada@example.com",
      phone: "+44 7700 900456",
      id_type: "passport",
      id_number: "P123456",
      date_of_birth: "1990-05-05",
      address: {
        street: "12 King Street",
        city: "London",
        postal_code: "SW1A 1AA",
        country: "UK",
        region: "Greater London",
      },
      preferences: {
        vip: true,
        language: "English",
        dietary: "Vegetarian",
        notes: "Late checkout",
        loyalty_tier: "gold",
      },
      status: "active",
    }),
  );
  await waitFor(() => expect(screen.queryByRole("dialog", { name: "Edit guest" })).not.toBeInTheDocument());
  expect(
    await within(screen.getByRole("dialog", { name: "Guest profile" })).findByText("+44 7700 900456"),
  ).toBeInTheDocument();
});

test("opens a guest from a deep link and clears the parameter on close", async () => {
  window.location.hash = "#guests?guest=guest-ada";
  renderWithQuery(<Guests token="t" />);

  const drawer = await screen.findByRole("dialog", { name: "Guest profile" });
  expect(await within(drawer).findByText("High floor")).toBeInTheDocument();
  expect(vi.mocked(getGuestProfile)).toHaveBeenCalledWith("t", "guest-ada");
  await waitFor(() => expect(window.location.hash).toContain("guest=guest-ada"));

  fireEvent.click(within(drawer).getByRole("button", { name: "Close panel" }));
  await waitFor(() => expect(screen.queryByRole("dialog", { name: "Guest profile" })).not.toBeInTheDocument());
  expect(window.location.hash).not.toContain("guest=");
});

test("shows empty state and recovers from directory errors", async () => {
  vi.mocked(listGuestProfiles).mockResolvedValueOnce([]);
  const { unmount } = renderWithQuery(<Guests token="t" />);
  expect(await screen.findByText("No guests yet")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /add guest/i })).toBeInTheDocument();
  unmount();

  vi.mocked(listGuestProfiles).mockRejectedValueOnce(new Error("409: boom"));
  renderWithQuery(<Guests token="t" />);
  expect(await screen.findByRole("alert")).toHaveTextContent("boom");
  vi.mocked(listGuestProfiles).mockResolvedValue([ada]);
  fireEvent.click(screen.getByRole("button", { name: /try again/i }));
  expect(await screen.findByRole("row", { name: /Ada Guest/ })).toBeInTheDocument();
});

test("navigates to the new reservation form prefilled with the selected guest", async () => {
  renderWithQuery(<Guests token="t" />);
  await screen.findByRole("row", { name: /Ada Guest/ });
  fireEvent.click(screen.getByRole("button", { name: "View Ada Guest" }));

  const drawer = await screen.findByRole("dialog", { name: "Guest profile" });
  await within(drawer).findByText("High floor");
  fireEvent.click(within(drawer).getByRole("button", { name: "New reservation" }));

  expect(window.location.hash).toBe("#reservations?new=1&guest=guest-ada");
  expect(screen.getByRole("button", { name: "View Ada Guest" })).toHaveClass("min-h-10");
});

test("surfaces duplicate check errors with a retry instead of silently skipping warnings", async () => {
  vi.mocked(findDuplicateGuests)
    .mockRejectedValueOnce(new Error("503: duplicate service unavailable"))
    .mockResolvedValueOnce([]);
  renderWithQuery(<Guests token="t" />);
  await screen.findByRole("row", { name: /Ada Guest/ });
  fireEvent.click(screen.getByRole("button", { name: /new guest/i }));
  const dialog = await screen.findByRole("dialog", { name: "New guest" });

  fireEvent.change(within(dialog).getByLabelText(/^email/i), { target: { value: "ada@example.com" } });
  expect(await within(dialog).findByRole("alert", {}, { timeout: 3000 })).toHaveTextContent(
    "duplicate service unavailable",
  );
  fireEvent.click(within(dialog).getByRole("button", { name: /try again/i }));
  await waitFor(() => expect(vi.mocked(findDuplicateGuests)).toHaveBeenCalledTimes(2));
  await waitFor(() =>
    expect(within(dialog).queryByText(/duplicate service unavailable/)).not.toBeInTheDocument(),
  );
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Guests token="t" />);
  await screen.findByRole("row", { name: /Ada Guest/ });
  await expectNoA11yViolations(container);

  fireEvent.click(screen.getByRole("row", { name: /Ada Guest/ }));
  const drawer = await screen.findByRole("dialog", { name: "Guest profile" });
  await within(drawer).findByText("High floor");
  await expectNoA11yViolations(drawer);

  fireEvent.click(within(drawer).getByRole("button", { name: "Edit profile" }));
  const dialog = await screen.findByRole("dialog", { name: "Edit guest" });
  await expectNoA11yViolations(dialog);
});
