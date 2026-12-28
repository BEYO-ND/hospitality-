import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { createInventoryItem, listProperties, postStockMovement } from "../api";
import { Inventory } from "./Inventory";

vi.mock("../api", () => ({
  listStockBalances: vi.fn().mockResolvedValue([
    {
      item_id: "item-1",
      warehouse_id: "wh-1",
      item_code: "BEER",
      item_name: "House Beer",
      warehouse_code: "MAIN",
      warehouse_name: "Main Store",
      quantity: "5.0000",
      average_cost: "2.0000",
    },
  ]),
  listStockMovements: vi.fn().mockResolvedValue([
    {
      id: "m1",
      movement_type: "receipt",
      quantity: "5.0000",
      unit_cost: "2.0000",
      item_id: "item-1",
      item_code: "BEER",
      item_name: "House Beer",
      warehouse_name: "Main Store",
      posted_at: "2026-12-23T10:00:00Z",
    },
  ]),
  listProperties: vi.fn().mockResolvedValue([{ id: "prop-1", code: "P1", name: "Grand Horizon" }]),
  listInventoryItems: vi
    .fn()
    .mockResolvedValue([
      { id: "item-1", code: "BEER", name: "House Beer", status: "active", property_id: "prop-1", base_uom_id: "uom-1" },
    ]),
  listWarehouses: vi
    .fn()
    .mockResolvedValue([{ id: "wh-1", code: "MAIN", name: "Main Store", warehouse_type: "central" }]),
  listUoms: vi.fn().mockResolvedValue([{ id: "uom-1", code: "BTL", name: "Bottle", dimension: "count" }]),
  listInventoryCategories: vi.fn().mockResolvedValue([
    { id: "cat-1", code: "FOOD", name: "Food", status: "active" },
  ]),
  createInventoryItem: vi.fn().mockResolvedValue({ id: "item-2", code: "RICE" }),
  postStockMovement: vi.fn().mockResolvedValue({ id: "m2", quantity: "1.0000", unit_cost: "3.0000" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("shows human-readable balances and posts a movement via named selectors", async () => {
  renderWithQuery(<Inventory token="t" />);

  expect((await screen.findAllByText("House Beer")).length).toBeGreaterThan(0);
  expect(screen.getAllByText("Main Store").length).toBeGreaterThan(0);
  expect(screen.getAllByText("5.0000").length).toBeGreaterThan(0);

  const form = within(document.getElementById("post-movement")!);
  fireEvent.change(form.getByRole("combobox", { name: "Property" }), { target: { value: "prop-1" } });
  fireEvent.change(form.getByRole("combobox", { name: "Item" }), { target: { value: "item-1" } });
  fireEvent.change(form.getByRole("combobox", { name: "Warehouse" }), { target: { value: "wh-1" } });
  // Selecting the item defaults its base unit of measure.
  expect(form.getByRole("combobox", { name: "Unit of measure" })).toHaveValue("uom-1");
  fireEvent.change(form.getByLabelText("Quantity"), { target: { value: "3" } });
  fireEvent.change(form.getByLabelText("Unit cost"), { target: { value: "4" } });
  fireEvent.click(form.getByRole("button", { name: /^post$/i }));

  await waitFor(() => expect(vi.mocked(postStockMovement)).toHaveBeenCalledTimes(1));
  const payload = vi.mocked(postStockMovement).mock.calls[0][1];
  expect(payload.item_id).toBe("item-1");
  expect(payload.uom_id).toBe("uom-1");
  expect(payload.quantity).toBe("3");
  expect(payload.unit_cost).toBe("4");
});

test("creates an item via the new item form", async () => {
  renderWithQuery(<Inventory token="t" />);
  await screen.findByText("Food — FOOD");
  const form = document.getElementById("new-item")!;
  fireEvent.change(within(form).getByLabelText("Code"), { target: { value: "RICE" } });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Rice" } });
  const createButton = within(form).getByRole("button", { name: "Create item" });
  expect(createButton).toBeDisabled();
  fireEvent.change(within(form).getByRole("combobox", { name: "Category" }), { target: { value: "cat-1" } });
  fireEvent.change(within(form).getByRole("combobox", { name: "Base unit" }), { target: { value: "uom-1" } });
  expect(createButton).toBeEnabled();
  fireEvent.click(createButton);
  await waitFor(() => expect(vi.mocked(createInventoryItem)).toHaveBeenCalledTimes(1));
  expect(vi.mocked(createInventoryItem).mock.calls[0][1]).toMatchObject({
    code: "RICE",
    name: "Rice",
    category_id: "cat-1",
    base_uom_id: "uom-1",
  });
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Inventory token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});

test("is not dirty on initial load or after posting a movement", async () => {
  let activeBeforeUnload = 0;
  const originalAdd = window.addEventListener.bind(window);
  const originalRemove = window.removeEventListener.bind(window);
  const addSpy = vi
    .spyOn(window, "addEventListener")
    .mockImplementation(((type: string, listener: EventListenerOrEventListenerObject, options?: unknown) => {
      if (type === "beforeunload") activeBeforeUnload += 1;
      return originalAdd(type, listener as EventListener, options as AddEventListenerOptions | boolean | undefined);
    }) as typeof window.addEventListener);
  const removeSpy = vi
    .spyOn(window, "removeEventListener")
    .mockImplementation(((type: string, listener: EventListenerOrEventListenerObject) => {
      if (type === "beforeunload") activeBeforeUnload -= 1;
      return originalRemove(type, listener as EventListener);
    }) as typeof window.removeEventListener);
  const beforeUnload = () => activeBeforeUnload;
  try {
    renderWithQuery(<Inventory token="t" />);
    await screen.findAllByText("House Beer");
    expect(beforeUnload()).toBe(0);

    const form = within(document.getElementById("post-movement")!);
    fireEvent.change(form.getByRole("combobox", { name: "Property" }), { target: { value: "prop-1" } });
    fireEvent.change(form.getByRole("combobox", { name: "Item" }), { target: { value: "item-1" } });
    fireEvent.change(form.getByRole("combobox", { name: "Warehouse" }), { target: { value: "wh-1" } });
    expect(beforeUnload()).toBe(1);

    fireEvent.click(form.getByRole("button", { name: /^post$/i }));
    await waitFor(() => expect(vi.mocked(postStockMovement)).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(beforeUnload()).toBe(0));
    expect(form.getByLabelText("Quantity")).toHaveValue("1");
  } finally {
    addSpy.mockRestore();
    removeSpy.mockRestore();
  }
});

test("shows reference query errors without false create-property links", async () => {
  vi.mocked(listProperties).mockRejectedValueOnce(new Error("Properties offline"));
  renderWithQuery(<Inventory token="t" />);

  expect(await screen.findByText("Properties offline")).toBeInTheDocument();
  expect(screen.queryByText("Create a property")).not.toBeInTheDocument();
});
