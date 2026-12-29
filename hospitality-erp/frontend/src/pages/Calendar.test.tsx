import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { listReservations } from "../api";
import { Calendar } from "./Calendar";

vi.mock("../api", () => ({
  listReservations: vi.fn(),
}));

function iso(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

test("renders the weekday headers, reservation chips and the selected day detail", async () => {
  const now = new Date();
  const start = new Date(now.getFullYear(), now.getMonth(), 1);
  const end = new Date(now.getFullYear(), now.getMonth() + 1, 1);
  vi.mocked(listReservations).mockResolvedValue([
    {
      id: "r1",
      code: "RSV-1",
      status_code: "confirmed",
      check_in_date: iso(start),
      check_out_date: iso(end),
      total_amount: "0.0000",
      accommodation_unit_id: null,
      guest_name: "Amina Perera",
      adults: 2,
      children: 1,
    },
  ]);
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <Calendar token="t" />
    </QueryClientProvider>,
  );

  for (const weekday of ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]) {
    expect(await screen.findByText(weekday)).toBeInTheDocument();
  }
  expect((await screen.findAllByText("RSV-1")).length).toBeGreaterThan(0);
  expect(screen.getByText("Occupied")).toBeInTheDocument();
  expect(screen.getByText("Available")).toBeInTheDocument();
  expect(await screen.findByText("Selected day")).toBeInTheDocument();
  expect(await screen.findByText(/2 adults, 1 child/)).toBeInTheDocument();
  const chips = await screen.findAllByText("RSV-1");
  expect(chips.length).toBeGreaterThan(0);
});
