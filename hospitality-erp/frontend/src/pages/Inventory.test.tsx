import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { postStockMovement } from "../api";
import { Inventory } from "./Inventory";

vi.mock("../api", () => ({
  listStockBalances: vi
    .fn()
    .mockResolvedValue([{ item_id: "item-1", warehouse_id: "wh-1", quantity: "5.0000", average_cost: "2.0000" }]),
  listStockMovements: vi
    .fn()
    .mockResolvedValue([{ id: "m1", movement_type: "receipt", quantity: "5.0000", unit_cost: "2.0000" }]),
  postStockMovement: vi.fn().mockResolvedValue({ id: "m2", quantity: "1.0000", unit_cost: "3.0000" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("shows balances and posts a movement", async () => {
  renderWithQuery(<Inventory token="t" />);

  expect((await screen.findAllByText("5.0000")).length).toBeGreaterThan(0);
  expect(screen.getAllByText("2.0000").length).toBeGreaterThan(0);

  fireEvent.change(screen.getByPlaceholderText("Property ID"), {
    target: { value: "11111111-1111-1111-1111-111111111111" },
  });
  fireEvent.change(screen.getByPlaceholderText("Item ID"), { target: { value: "item-1" } });
  fireEvent.change(screen.getByPlaceholderText("Warehouse ID"), { target: { value: "wh-1" } });
  fireEvent.change(screen.getByPlaceholderText("UoM ID"), { target: { value: "uom-1" } });
  fireEvent.change(screen.getByPlaceholderText("Quantity"), { target: { value: "3" } });
  fireEvent.change(screen.getByPlaceholderText("Unit cost"), { target: { value: "4" } });
  fireEvent.click(screen.getByRole("button", { name: /^post$/i }));

  await waitFor(() => expect(vi.mocked(postStockMovement)).toHaveBeenCalledTimes(1));
  const payload = vi.mocked(postStockMovement).mock.calls[0][1];
  expect(payload.item_id).toBe("item-1");
  expect(payload.quantity).toBe("3");
  expect(payload.unit_cost).toBe("4");
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Inventory token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
