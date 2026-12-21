import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { addOrderLine } from "../api";
import { Restaurant } from "./Restaurant";

vi.mock("../api", () => ({
  listOrders: vi
    .fn()
    .mockResolvedValue([{ id: "o1", order_number: "ORD-1", status_code: "open", total_amount: "0.0000" }]),
  createOrder: vi.fn(),
  addOrderLine: vi.fn().mockResolvedValue({ id: "l1", line_no: 1, unit_price: "8.0000", tax_amount: "0.0000" }),
  submitOrder: vi.fn(),
  completeOrder: vi.fn(),
  cancelOrder: vi.fn(),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("collects several lines before posting them", async () => {
  renderWithQuery(<Restaurant token="t" />);
  fireEvent.click(await screen.findByRole("row", { name: /ORD-1/ }, { timeout: 5000 }));

  fireEvent.change(screen.getByPlaceholderText("Menu item ID"), { target: { value: "item-1" } });
  fireEvent.click(screen.getByRole("button", { name: /add to draft/i }));
  fireEvent.change(screen.getByPlaceholderText("Menu item ID"), { target: { value: "item-2" } });
  fireEvent.click(screen.getByRole("button", { name: /add to draft/i }));

  expect(screen.getByText(/item-1/)).toBeInTheDocument();
  expect(screen.getByText(/item-2/)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /submit 2 line/i }));
  await waitFor(() => expect(vi.mocked(addOrderLine)).toHaveBeenCalledTimes(2), { timeout: 5000 });
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Restaurant token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
