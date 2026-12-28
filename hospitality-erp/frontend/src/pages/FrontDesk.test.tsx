import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { reservationAction } from "../api";
import { todayIso } from "../lib/dates";
import { FrontDesk } from "./FrontDesk";

vi.mock("../api", () => {
  const now = new Date();
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  return {
    listProperties: vi
      .fn()
      .mockResolvedValue([{ id: "p1", code: "GRD", name: "Grand Hotel" }]),
    listReservations: vi.fn().mockResolvedValue([
      {
        id: "r1",
        code: "RSV-1",
        guest_name: "Amina Perera",
        status_code: "confirmed",
        check_in_date: today,
        check_out_date: "2099-01-05",
        total_amount: "250.0000",
        property_id: "p1",
        property_name: "Grand Hotel",
        accommodation_unit_name: "101",
      },
      {
        id: "r2",
        code: "RSV-2",
        guest_name: "Liam Fernando",
        status_code: "checked_in",
        check_in_date: "2099-01-01",
        check_out_date: today,
        total_amount: "180.0000",
        property_id: "p1",
        property_name: "Grand Hotel",
        accommodation_unit_name: "102",
      },
    ]),
    reservationAction: vi.fn().mockResolvedValue({}),
  };
});

function renderFrontDesk(onNavigate = vi.fn()) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <FrontDesk token="t" onNavigate={onNavigate} />
    </QueryClientProvider>,
  );
  return onNavigate;
}

test("confirms check-in and check-out from labelled filter cards and navigates to details", async () => {
  const onNavigate = renderFrontDesk();

  expect(await screen.findByText("Amina Perera")).toBeInTheDocument();
  expect(screen.getByLabelText("Date")).toHaveValue(todayIso());

  fireEvent.click(screen.getAllByRole("button", { name: "Check in" })[0]);
  expect(screen.getByRole("heading", { name: "Check in RSV-1?" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Check in guest" }));
  await waitFor(() => expect(vi.mocked(reservationAction)).toHaveBeenCalledWith("t", "r1", "check-in"));

  fireEvent.click(screen.getAllByRole("button", { name: "Check out" })[0]);
  expect(screen.getByRole("heading", { name: "Check out RSV-2?" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Check out guest" }));
  await waitFor(() => expect(vi.mocked(reservationAction)).toHaveBeenCalledWith("t", "r2", "check-out"));

  fireEvent.click(screen.getAllByRole("button", { name: "View details" })[0]);
  expect(onNavigate).toHaveBeenCalledWith("reservations");
});

test("has no detectable accessibility violations", async () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const { container } = render(
    <QueryClientProvider client={client}>
      <main>
        <FrontDesk token="t" />
      </main>
    </QueryClientProvider>,
  );
  await screen.findByText("Amina Perera");
  await expectNoA11yViolations(container);
});
