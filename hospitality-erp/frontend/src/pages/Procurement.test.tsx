import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import {
  approvePurchaseRequest,
  createPurchaseRequest,
  issuePurchaseOrder,
  orderFromRequest,
  submitPurchaseRequest,
} from "../api";
import { Procurement } from "./Procurement";

vi.mock("../api", () => ({
  listPurchaseRequests: vi.fn().mockResolvedValue([{ id: "req-1", request_number: "PR-1", status: "draft" }]),
  listPurchaseOrders: vi.fn().mockResolvedValue([{ id: "po-1", order_number: "PO-1", status: "draft" }]),
  listProperties: vi.fn().mockResolvedValue([{ id: "prop-1", code: "P1", name: "Grand Horizon" }]),
  listInventoryItems: vi.fn().mockResolvedValue([
    {
      id: "item-1",
      code: "CHEM",
      name: "Pool chemicals",
      status: "active",
      property_id: "prop-1",
      base_uom_id: "uom-1",
    },
  ]),
  listUoms: vi.fn().mockResolvedValue([{ id: "uom-1", code: "KG", name: "Kilogram", dimension: "mass" }]),
  listSuppliers: vi.fn().mockResolvedValue([{ id: "sup-1", code: "SUP1", name: "Fresh Foods Ltd", status: "active" }]),
  listLegalEntities: vi
    .fn()
    .mockResolvedValue([{ id: "entity-1", code: "LE1", legal_name: "Horizon Resorts Ltd", status: "active" }]),
  createPurchaseRequest: vi.fn().mockResolvedValue({ id: "req-2", request_number: "PR-2", status: "draft" }),
  submitPurchaseRequest: vi.fn().mockResolvedValue({ id: "req-1", request_number: "PR-1", status: "submitted" }),
  approvePurchaseRequest: vi.fn().mockResolvedValue({ id: "req-1", request_number: "PR-1", status: "approved" }),
  orderFromRequest: vi.fn().mockResolvedValue({ id: "po-2", order_number: "PO-2", status: "draft" }),
  issuePurchaseOrder: vi.fn().mockResolvedValue({ id: "po-1", order_number: "PO-1", status: "issued" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists purchase requests and orders", async () => {
  renderWithQuery(<Procurement token="t" />);
  expect(await screen.findByText("PR-1")).toBeInTheDocument();
  expect(await screen.findByText("PO-1")).toBeInTheDocument();
});

test("creates a request and runs the approval and ordering chain with named dropdowns", async () => {
  renderWithQuery(<Procurement token="t" />);
  expect(await screen.findByRole("option", { name: "Pool chemicals — CHEM" })).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Property" }), { target: { value: "prop-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Inventory item (optional)" }), {
    target: { value: "item-1" },
  });
  fireEvent.change(screen.getByPlaceholderText("Line description"), { target: { value: "Chemicals" } });
  fireEvent.change(screen.getByPlaceholderText("Quantity"), { target: { value: "5" } });
  fireEvent.change(screen.getByPlaceholderText("Estimated unit cost"), { target: { value: "12" } });
  fireEvent.click(screen.getByRole("button", { name: /create request/i }));
  await waitFor(() =>
    expect(vi.mocked(createPurchaseRequest)).toHaveBeenCalledWith("t", {
      property_id: "prop-1",
      lines: [
        {
          description: "Chemicals",
          quantity: "5",
          estimated_unit_cost: "12",
          inventory_item_id: "item-1",
          uom_id: "uom-1",
        },
      ],
    }),
  );

  fireEvent.click((await screen.findAllByRole("button", { name: /^select$/i }))[0]);
  fireEvent.click(screen.getByRole("button", { name: /^submit$/i }));
  await waitFor(() => expect(vi.mocked(submitPurchaseRequest)).toHaveBeenCalledWith("t", "req-1"));

  fireEvent.click(screen.getByRole("button", { name: /^approve$/i }));
  await waitFor(() => expect(vi.mocked(approvePurchaseRequest)).toHaveBeenCalledWith("t", "req-1", "approved"));

  fireEvent.change(screen.getByRole("combobox", { name: "Supplier" }), { target: { value: "sup-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Legal entity" }), { target: { value: "entity-1" } });
  fireEvent.click(screen.getByRole("button", { name: /create order from request/i }));
  await waitFor(() =>
    expect(vi.mocked(orderFromRequest)).toHaveBeenCalledWith("t", "req-1", {
      supplier_id: "sup-1",
      legal_entity_id: "entity-1",
    }),
  );

  fireEvent.click(screen.getByRole("button", { name: /^issue$/i }));
  await waitFor(() => expect(vi.mocked(issuePurchaseOrder)).toHaveBeenCalledWith("t", "po-1"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Procurement token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
