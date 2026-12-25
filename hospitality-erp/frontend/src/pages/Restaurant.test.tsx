import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { addOrderLine, createMenuItem, createOrder } from "../api";
import { Restaurant } from "./Restaurant";

vi.mock("../api", () => ({
  listOrders: vi
    .fn()
    .mockResolvedValue([{ id: "o1", order_number: "ORD-1", status_code: "open", total_amount: "0.0000" }]),
  listProperties: vi.fn().mockResolvedValue([{ id: "p1", code: "P1", name: "Grand Horizon" }]),
  listOutlets: vi.fn().mockResolvedValue([{ id: "out1", property_id: "p1", code: "DIN", name: "Main Dining" }]),
  listMenuItems: vi.fn().mockResolvedValue([
    { id: "item-1", property_id: "p1", outlet_id: "out1", code: "C1", name: "Club Sandwich" },
    { id: "item-2", property_id: "p1", outlet_id: "out1", code: "S1", name: "Tomato Soup" },
  ]),
  createOrder: vi.fn().mockResolvedValue({ id: "o2", order_number: "ORD-2", status_code: "open", total_amount: "0" }),
  createMenuItem: vi.fn().mockResolvedValue({ id: "item-3", code: "SALAD" }),
  addOrderLine: vi.fn().mockResolvedValue({ id: "l1", line_no: 1, unit_price: "8.0000", tax_amount: "0.0000" }),
  submitOrder: vi.fn(),
  completeOrder: vi.fn(),
  cancelOrder: vi.fn(),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("creates an order using human-readable property and outlet dropdowns", async () => {
  renderWithQuery(<Restaurant token="t" />);
  const orderForm = document.getElementById("new-order")!;
  await waitFor(() =>
    expect(within(orderForm).getByRole("option", { name: "Main Dining — DIN" })).toBeInTheDocument(),
  );

  fireEvent.change(within(orderForm).getByRole("combobox", { name: "Property" }), { target: { value: "p1" } });
  fireEvent.change(within(orderForm).getByRole("combobox", { name: "Outlet" }), { target: { value: "out1" } });
  fireEvent.click(within(orderForm).getByRole("button", { name: "Create order" }));

  await waitFor(() =>
    expect(vi.mocked(createOrder)).toHaveBeenCalledWith("t", {
      property_id: "p1",
      outlet_id: "out1",
      order_type: "dine_in",
      customer_type: "external_customer",
    }),
  );
});

test("collects several lines before posting them", async () => {
  renderWithQuery(<Restaurant token="t" />);
  fireEvent.click(await screen.findByRole("row", { name: /ORD-1/ }, { timeout: 5000 }));

  fireEvent.change(screen.getByRole("combobox", { name: "Menu item" }), { target: { value: "item-1" } });
  fireEvent.click(screen.getByRole("button", { name: /add to draft/i }));
  fireEvent.change(screen.getByRole("combobox", { name: "Menu item" }), { target: { value: "item-2" } });
  fireEvent.click(screen.getByRole("button", { name: /add to draft/i }));

  expect(screen.getByText(/Club Sandwich × 1/)).toBeInTheDocument();
  expect(screen.getByText(/Tomato Soup × 1/)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /submit 2 line/i }));
  await waitFor(() => expect(vi.mocked(addOrderLine)).toHaveBeenCalledTimes(2), { timeout: 5000 });
});

test("creates a menu item via the new item form", async () => {
  renderWithQuery(<Restaurant token="t" />);
  const form = document.getElementById("new-item")!;
  await waitFor(() => expect(within(form).getByRole("option", { name: "Main Dining — DIN" })).toBeInTheDocument());
  fireEvent.change(within(form).getByLabelText("Code"), { target: { value: "SALAD" } });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Salad" } });
  const createButton = within(form).getByRole("button", { name: "Create item" });
  expect(createButton).toBeDisabled();
  fireEvent.change(within(form).getByRole("combobox", { name: "Property" }), { target: { value: "p1" } });
  fireEvent.change(within(form).getByRole("combobox", { name: "Outlet" }), { target: { value: "out1" } });
  expect(createButton).toBeEnabled();
  fireEvent.click(createButton);
  await waitFor(() => expect(vi.mocked(createMenuItem)).toHaveBeenCalledTimes(1));
  expect(vi.mocked(createMenuItem).mock.calls[0][1]).toMatchObject({
    code: "SALAD",
    name: "Salad",
    property_id: "p1",
    outlet_id: "out1",
  });
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Restaurant token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
