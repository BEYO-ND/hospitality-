import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { getOccupancyReport } from "../api";
import { Reports } from "./Reports";

vi.mock("../api", () => ({
  getOccupancyReport: vi.fn().mockResolvedValue([
    {
      property_id: "prop-1",
      property_code: "GRD",
      property_name: "Grand Horizon",
      stay_date: "2026-12-01",
      rooms_occupied: 2,
    },
  ]),
  getRevenueReport: vi.fn().mockResolvedValue([
    {
      property_id: "prop-1",
      property_code: "GRD",
      property_name: "Grand Horizon",
      business_date: "2026-12-01",
      line_type: "room_charge",
      amount: "100.0000",
    },
  ]),
  getStockReport: vi.fn().mockResolvedValue([
    {
      item_id: "item-1",
      item_code: "BEER",
      item_name: "House Beer",
      warehouse_id: "wh-1",
      warehouse_code: "MAIN",
      warehouse_name: "Main Store",
      quantity: "5.0000",
      value_amount: "10.0000",
    },
  ]),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("renders the three reports with human-readable names", async () => {
  renderWithQuery(<Reports token="t" />);
  expect((await screen.findAllByText("2026-12-01")).length).toBeGreaterThan(0);
  expect(screen.getAllByText("Grand Horizon (GRD)").length).toBeGreaterThan(0);
  expect(screen.getByText("Room charge")).toBeInTheDocument();
  expect(screen.getByText("House Beer (BEER)")).toBeInTheDocument();
  expect(screen.getByText("Main Store (MAIN)")).toBeInTheDocument();
  expect(screen.getByText("10.0000")).toBeInTheDocument();
});

test("a preset re-queries with the new range", async () => {
  renderWithQuery(<Reports token="t" />);
  await screen.findAllByText("2026-12-01");
  vi.mocked(getOccupancyReport).mockClear();
  fireEvent.click(screen.getByRole("button", { name: /last 7 days/i }));
  await waitFor(() => expect(vi.mocked(getOccupancyReport)).toHaveBeenCalled());
  const [token, start, end] = vi.mocked(getOccupancyReport).mock.calls[0];
  expect(token).toBe("t");
  expect(new Date(start) <= new Date(end)).toBe(true);
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Reports token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
