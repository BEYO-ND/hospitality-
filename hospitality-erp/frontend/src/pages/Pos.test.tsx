import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { vi } from "vitest";
import {
  addPosSaleLine,
  applyPosAdjustments,
  applyPosDiscount,
  closePosShift,
  createMenuItem,
  createPosRefund,
  decidePosRefund,
  ensurePosRoles,
  getPermissions,
  getPosSale,
  holdPosSale,
  listHeldSales,
  resumePosSale,
  openPosSale,
  recordPosCashMovement,
  reprintPosReceipt,
  takePosPayment,
  voidPosSale,
} from "../api";
import { Pos } from "./Pos";

vi.mock("../api", () => ({
  listProperties: vi
    .fn()
    .mockResolvedValue([{ id: "prop-1", code: "P1", name: "Hotel", property_type: "hotel", status: "active" }]),
  listPosTerminals: vi
    .fn()
    .mockResolvedValue([{ id: "term-1", code: "T1", name: "Front till", status: "active", open_shift_id: "shift-1" }]),
  listFolios: vi.fn().mockResolvedValue([
    {
      id: "folio-1",
      code: "FOL-1",
      status: "open",
      guest_profile_id: "guest-1",
      guest_name: "Ada Guest",
      reservation_id: "res-1",
      reservation_code: "RES-100",
      property_id: "prop-1",
      property_code: "P1",
      property_name: "Hotel",
      balance: "100.0000",
      opened_at: "2026-12-22T09:00:00Z",
    },
  ]),
  listOutlets: vi.fn().mockResolvedValue([{ id: "out-1", property_id: "prop-1", code: "BAR", name: "Main Bar" }]),
  createMenuItem: vi.fn().mockResolvedValue({ id: "prod-3", code: "CAKE" }),
  listPosProducts: vi.fn().mockResolvedValue([
    { id: "prod-1", code: "ESP", name: "Espresso", item_type: "beverage", price: "3.5000" },
    { id: "prod-2", code: "TEA", name: "Tea", item_type: "beverage", price: "2.0000" },
  ]),
  openPosShift: vi.fn().mockResolvedValue({ id: "shift-1", status: "open" }),
  getPosShift: vi.fn().mockResolvedValue({
    shift_id: "shift-1",
    status: "open",
    opening_float: "100.0000",
    cash_payments: "0.0000",
    cash_in: "0.0000",
    cash_out: "0.0000",
    expected_cash: "100.0000",
    counted_cash: null,
    cash_variance: null,
    movements: [],
  }),
  recordPosCashMovement: vi.fn().mockResolvedValue({ id: "cm-1", movement_type: "in", amount: "10.0000" }),
  getPosShiftReport: vi.fn().mockImplementation((_token: string, _shift: string, kind: "x" | "z") =>
    Promise.resolve({
      kind: kind.toUpperCase(),
      shift_id: "shift-1",
      terminal_code: "T1",
      status: "open",
      opened_at: "2026-12-22T10:00:00Z",
      closed_at: null,
      sales_count: 2,
      gross_sales: "10.0000",
      discounts: "0.0000",
      tax: "0.0000",
      service_charge: "0.0000",
      tips: "0.0000",
      net_sales: "10.0000",
      payments: { cash: { amount: "10.0000", count: 2 } },
      payment_total: "10.0000",
      refunds_amount: "0.0000",
      refunds_count: 0,
      opening_float: "100.0000",
      cash_payments: "10.0000",
      cash_in: "0.0000",
      cash_out: "0.0000",
      expected_cash: "110.0000",
      counted_cash: null,
      cash_variance: null,
      generated_at: "2026-12-22T12:00:00Z",
    }),
  ),
  closePosShift: vi.fn().mockResolvedValue({
    id: "shift-1",
    terminal_id: "term-1",
    status: "closed",
    opening_float: "100.0000",
    expected_cash: "105.0000",
    counted_cash: "95.0000",
    cash_variance: "-10.0000",
    opened_at: "2026-12-22T10:00:00Z",
    closed_at: "2026-12-22T18:00:00Z",
  }),
  getPermissions: vi
    .fn()
    .mockResolvedValue([
      "guests.folio.read",
      "pos.discount.apply",
      "pos.payment.take",
      "pos.refund.approve",
      "pos.refund.request",
      "pos.sale.create",
      "pos.sale.read",
      "pos.sale.void",
      "pos.shift.close",
      "pos.shift.open",
      "pos.terminal.manage",
    ]),
  ensurePosRoles: vi.fn().mockResolvedValue([{ id: "role-1", code: "pos-cashier", permissions: [] }]),
  getPosConfig: vi.fn().mockResolvedValue({ tip_distribution: "pooled", service_charge_distribution: "house" }),
  applyPosDiscount: vi.fn().mockResolvedValue({
    id: "sale-1",
    sale_number: "S-1",
    status: "held",
    subtotal_amount: "2.0000",
    discount_amount: "0.5000",
    tax_amount: "0.0000",
    total_amount: "1.5000",
    held_at: null,
    completed_at: null,
    voided_at: null,
  }),
  voidPosSale: vi.fn().mockResolvedValue({ id: "sale-1", sale_number: "S-1", status: "voided" }),
  listHeldSales: vi.fn().mockResolvedValue([
    {
      held_sale_id: "held-1",
      sale_id: "sale-1",
      sale_number: "S-1",
      label: "S-1",
      note: null,
      total_amount: "2.0000",
      held_at: "2026-12-22T10:00:00Z",
    },
  ]),
  holdPosSale: vi.fn().mockResolvedValue({ held_sale_id: "held-2", label: "S-1" }),
  createPosRefund: vi.fn().mockResolvedValue({ id: "refund-1", status: "pending", amount: "2.0000" }),
  listPosRefunds: vi.fn().mockResolvedValue([
    {
      id: "refund-1",
      sale_id: "sale-1",
      sale_number: "S-1",
      amount: "2.0000",
      status: "pending",
      reason: "Broken cup",
      receipt_id: "receipt-1",
      created_at: "2026-12-22T10:00:00Z",
    },
  ]),
  decidePosRefund: vi.fn().mockResolvedValue({ id: "refund-1", status: "processed", amount: "2.0000" }),
  resumePosSale: vi.fn().mockResolvedValue({ id: "sale-1", sale_number: "S-1", status: "held" }),
  getPosSale: vi.fn().mockResolvedValue({
    id: "sale-1",
    sale_number: "S-1",
    status: "held",
    receipt_id: "receipt-1",
    subtotal_amount: "2.0000",
    discount_amount: "0.0000",
    tax_amount: "0.0000",
    total_amount: "2.0000",
    held_at: null,
    completed_at: null,
    voided_at: null,
    lines: [
      {
        id: "l1",
        line_no: 1,
        description: "Tea",
        quantity: "1.0000",
        unit_price: "2.0000",
        line_total: "2.0000",
        status: "active",
      },
    ],
    payments: [],
  }),
  applyPosAdjustments: vi.fn().mockResolvedValue({
    id: "sale-1",
    sale_number: "S-1",
    status: "held",
    subtotal_amount: "2.0000",
    discount_amount: "0.0000",
    tax_amount: "0.0000",
    total_amount: "3.2000",
    held_at: null,
    completed_at: null,
    voided_at: null,
  }),
  listPosSales: vi.fn().mockResolvedValue([
    {
      id: "sale-9",
      sale_number: "S-9",
      status: "completed",
      total_amount: "4.0000",
      created_at: "2026-12-22T10:00:00Z",
      receipt_id: "receipt-9",
    },
  ]),
  reprintPosReceipt: vi.fn().mockResolvedValue({
    receipt_id: "receipt-9",
    receipt_number: "R-S-9",
    printed_count: 1,
    sale_id: "sale-9",
    sale_number: "S-9",
    terminal_code: "T1",
    status: "completed",
    completed_at: "2026-12-22T10:00:00Z",
    currency_code: "LKR",
    subtotal: "4.0000",
    discount: "0.0000",
    tax: "0.0000",
    service_charge: "0.0000",
    tip: "0.0000",
    total: "4.0000",
    lines: [{ id: "l1", description: "Tea", quantity: "1.0000", unit_price: "4.0000", line_total: "4.0000" }],
    payments: [{ method: "cash", amount: "4.0000", paid_at: "2026-12-22T10:00:00Z" }],
  }),
  openPosSale: vi.fn().mockResolvedValue({ id: "sale-1", sale_number: "S-1", status: "held" }),
  addPosSaleLine: vi.fn().mockResolvedValue({ id: "line-1", line_total: "7.0000" }),
  takePosPayment: vi.fn().mockResolvedValue({ id: "pay-1", amount: "7.0000", status: "captured" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("rings up products and charges the cart", async () => {
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /espresso/i }));
  fireEvent.click(within(grid).getByRole("button", { name: /espresso/i }));
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));

  // 2 espresso + 1 tea = 9.00
  expect(screen.getByText(/charge.*9\.00/i)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /charge/i }));

  await waitFor(() =>
    expect(vi.mocked(openPosSale)).toHaveBeenCalledWith(
      "t",
      {
        terminal_id: "term-1",
        shift_id: "shift-1",
        property_id: "prop-1",
        tax_inclusive: false,
      },
      expect.any(String),
    ),
  );
  await waitFor(() => expect(vi.mocked(addPosSaleLine)).toHaveBeenCalledTimes(2));
  expect(vi.mocked(addPosSaleLine)).toHaveBeenCalledWith(
    "t",
    "sale-1",
    expect.objectContaining({ menu_item_id: "prod-1" }),
  );
  await waitFor(() =>
    expect(vi.mocked(takePosPayment)).toHaveBeenCalledWith("t", "sale-1", {
      method: "cash",
      amount: "9.00",
      idempotency_key: expect.any(String),
    }),
  );
  expect(await screen.findByText(/last sale: S-1/i)).toBeInTheDocument();
});

test("changes quantities in the cart", async () => {
  renderWithQuery(<Pos token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /tea/i }));
  fireEvent.click(screen.getByRole("button", { name: /increase tea/i }));
  expect(screen.getByText(/2 ×/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /decrease tea/i }));
  fireEvent.click(screen.getByRole("button", { name: /decrease tea/i }));
  expect(screen.getByText(/tap a product/i)).toBeInTheDocument();
});

test("searches products as you type", async () => {
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.change(screen.getByLabelText("Search products"), { target: { value: "tea" } });
  await waitFor(() => expect(within(grid).queryByRole("button", { name: /espresso/i })).not.toBeInTheDocument());
  expect(within(grid).getByRole("button", { name: /tea/i })).toBeInTheDocument();
});

test("adds a scanned barcode to the cart", async () => {
  renderWithQuery(<Pos token="t" />);
  await screen.findByRole("region", { name: "Products" });
  const scan = screen.getByLabelText("Scan barcode or QR");

  fireEvent.change(scan, { target: { value: "TEA" } });
  fireEvent.submit(scan.closest("form")!);
  expect(await screen.findByText(/1 ×/)).toBeInTheDocument();

  fireEvent.change(scan, { target: { value: "UNKNOWN" } });
  fireEvent.submit(scan.closest("form")!);
  expect(screen.getAllByText(/1 ×/)).toHaveLength(1);
});

test("charges with Ctrl+Enter", async () => {
  vi.mocked(openPosSale).mockClear();
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));
  fireEvent.keyDown(window, { key: "Enter", ctrlKey: true });
  await waitFor(() => expect(vi.mocked(openPosSale)).toHaveBeenCalled());
});

test("prints the receipt of the last sale", async () => {
  const print = vi.spyOn(window, "print").mockImplementation(() => {});
  try {
    renderWithQuery(<Pos token="t" />);
    const grid = await screen.findByRole("region", { name: "Products" });
    fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));
    fireEvent.click(screen.getByRole("button", { name: /charge/i }));
    fireEvent.click(await screen.findByRole("button", { name: /print receipt/i }));
    await waitFor(() => expect(print).toHaveBeenCalled());
    expect(document.getElementById("print-section")).toHaveTextContent("S-1");
  } finally {
    print.mockRestore();
  }
});

test("splits a payment across methods", async () => {
  vi.mocked(takePosPayment).mockClear();
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));

  const amount = screen.getByLabelText("Amount tendered");
  fireEvent.change(amount, { target: { value: "1" } });
  fireEvent.click(screen.getByRole("button", { name: "Add payment" }));

  fireEvent.change(screen.getByLabelText("Payment method"), { target: { value: "card" } });
  fireEvent.change(screen.getByLabelText("Amount tendered"), { target: { value: "1" } });
  fireEvent.click(screen.getByRole("button", { name: "Add payment" }));

  fireEvent.click(screen.getByRole("button", { name: /charge/i }));
  await waitFor(() => expect(vi.mocked(takePosPayment)).toHaveBeenCalledTimes(2));
  expect(vi.mocked(takePosPayment)).toHaveBeenNthCalledWith(1, "t", "sale-1", {
    method: "cash",
    amount: "1.00",
    idempotency_key: expect.any(String),
  });
  expect(vi.mocked(takePosPayment)).toHaveBeenNthCalledWith(2, "t", "sale-1", {
    method: "card",
    amount: "1.00",
    idempotency_key: expect.any(String),
  });
});

test("records a cash movement and closes the shift", async () => {
  renderWithQuery(<Pos token="t" />);
  expect(await screen.findByText(/expected/i)).toBeInTheDocument();

  fireEvent.change(screen.getByLabelText("Amount"), { target: { value: "10" } });
  fireEvent.change(screen.getByLabelText("Reason"), { target: { value: "Float top-up" } });
  fireEvent.click(screen.getByRole("button", { name: "Record cash" }));
  await waitFor(() =>
    expect(vi.mocked(recordPosCashMovement)).toHaveBeenCalledWith("t", "shift-1", {
      movement_type: "in",
      amount: "10",
      reason: "Float top-up",
    }),
  );

  fireEvent.change(screen.getByLabelText("Counted cash"), { target: { value: "95" } });
  fireEvent.click(screen.getByRole("button", { name: "Close shift" }));
  await waitFor(() => expect(vi.mocked(closePosShift)).toHaveBeenCalledWith("t", "shift-1", "95"));
});

test("loads and prints an X report", async () => {
  const print = vi.spyOn(window, "print").mockImplementation(() => {});
  try {
    renderWithQuery(<Pos token="t" />);
    await screen.findByText(/expected/i);
    fireEvent.click(screen.getByRole("button", { name: "X report" }));
    expect(await screen.findByText(/X report · T1/)).toBeInTheDocument();
    expect(screen.getByText("Payment mix")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Print report" }));
    await waitFor(() => expect(print).toHaveBeenCalled());
    expect(document.getElementById("print-section")).toHaveTextContent("Net sales");
  } finally {
    print.mockRestore();
  }
});

test("sets up the standard POS roles", async () => {
  renderWithQuery(<Pos token="t" />);
  await screen.findByText(/expected/i);
  fireEvent.click(screen.getByRole("button", { name: "Set up POS roles" }));
  await waitFor(() => expect(vi.mocked(ensurePosRoles)).toHaveBeenCalledWith("t"));
});

test("hides drawer administration without permission", async () => {
  vi.mocked(getPermissions).mockResolvedValueOnce(["pos.sale.read", "pos.sale.create", "pos.payment.take"]);
  renderWithQuery(<Pos token="t" />);
  await screen.findByText(/expected/i);
  expect(screen.queryByRole("button", { name: "Close shift" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Set up POS roles" })).not.toBeInTheDocument();
});

test("reprints a receipt from sale history", async () => {
  const print = vi.spyOn(window, "print").mockImplementation(() => {});
  try {
    renderWithQuery(<Pos token="t" />);
    fireEvent.click(await screen.findByRole("button", { name: /S-9/ }));
    await waitFor(() => expect(vi.mocked(reprintPosReceipt)).toHaveBeenCalledWith("t", "receipt-9"));
    await waitFor(() => expect(print).toHaveBeenCalled());
  } finally {
    print.mockRestore();
  }
});

test("queues a sale offline and replays it when back online", async () => {
  localStorage.clear();
  const original = Object.getOwnPropertyDescriptor(Navigator.prototype, "onLine");
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value: false });
  vi.mocked(openPosSale).mockClear();
  try {
    renderWithQuery(<Pos token="t" />);
    const grid = await screen.findByRole("region", { name: "Products" });
    fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));
    fireEvent.click(screen.getByRole("button", { name: /charge/i }));

    expect(await screen.findByText(/1 sale\(s\) queued/i)).toBeInTheDocument();
    expect(vi.mocked(openPosSale)).not.toHaveBeenCalled();

    Object.defineProperty(window.navigator, "onLine", { configurable: true, value: true });
    fireEvent(window, new Event("online"));

    await waitFor(() => expect(vi.mocked(openPosSale)).toHaveBeenCalled());
    expect(vi.mocked(openPosSale)).toHaveBeenCalledWith(
      "t",
      expect.objectContaining({ terminal_id: "term-1", shift_id: "shift-1", property_id: "prop-1" }),
      expect.any(String),
    );
    await waitFor(() => expect(screen.queryByText(/sale\(s\) queued/i)).not.toBeInTheDocument());
  } finally {
    Object.defineProperty(window.navigator, "onLine", original ?? { configurable: true, value: true });
    localStorage.clear();
  }
});

test("charges a sale to a named open guest folio", async () => {
  vi.mocked(openPosSale).mockClear();
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));
  expect(await screen.findByRole("option", { name: /FOL-1 · Ada Guest/ })).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Guest folio"), { target: { value: "folio-1" } });
  fireEvent.click(screen.getByRole("button", { name: /charge/i }));

  await waitFor(() =>
    expect(vi.mocked(openPosSale)).toHaveBeenCalledWith(
      "t",
      expect.objectContaining({ guest_folio_id: "folio-1" }),
      expect.any(String),
    ),
  );
});

test("requires a guest folio before taking a room charge", async () => {
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));
  fireEvent.change(screen.getByLabelText("Payment method"), { target: { value: "room_charge" } });

  expect(screen.getByText("Choose a guest folio to take a room charge.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Add payment" })).toBeDisabled();
  expect(screen.getByRole("button", { name: /charge/i })).toBeDisabled();

  fireEvent.change(screen.getByLabelText("Guest folio"), { target: { value: "folio-1" } });
  expect(screen.queryByText("Choose a guest folio to take a room charge.")).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Add payment" })).toBeEnabled();
  expect(screen.getByRole("button", { name: /charge/i })).toBeEnabled();
});

test("adds a tip and service charge before charging", async () => {
  vi.mocked(applyPosAdjustments).mockClear();
  vi.mocked(takePosPayment).mockClear();
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));

  fireEvent.change(screen.getByLabelText("Tip"), { target: { value: "1" } });
  fireEvent.click(screen.getByRole("button", { name: "10%" }));
  fireEvent.click(screen.getByRole("button", { name: /charge/i }));

  await waitFor(() =>
    expect(vi.mocked(applyPosAdjustments)).toHaveBeenCalledWith("t", "sale-1", {
      tip_amount: "1.00",
      service_charge_amount: "0.20",
    }),
  );
  await waitFor(() =>
    expect(vi.mocked(takePosPayment)).toHaveBeenCalledWith("t", "sale-1", expect.objectContaining({ amount: "3.20" })),
  );
});

test("holds the cart and resumes a parked sale", async () => {
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));
  fireEvent.click(screen.getByRole("button", { name: "Hold sale" }));
  await waitFor(() => expect(vi.mocked(holdPosSale)).toHaveBeenCalledWith("t", "sale-1", { label: "S-1" }));

  fireEvent.click(await screen.findByRole("button", { name: /^S-1/ }));
  await waitFor(() =>
    expect(vi.mocked(resumePosSale)).toHaveBeenCalledWith("t", "held-1", {
      terminal_id: "term-1",
      shift_id: "shift-1",
    }),
  );
  await waitFor(() => expect(vi.mocked(getPosSale)).toHaveBeenCalledWith("t", "sale-1"));
  expect(await screen.findByText(/1 ×/)).toBeInTheDocument();
});

test("requests a refund for returned lines and a manager approves it", async () => {
  renderWithQuery(<Pos token="t" />);
  await screen.findByRole("region", { name: "Products" });

  fireEvent.click(await screen.findByRole("button", { name: "Return" }));
  fireEvent.change(await screen.findByLabelText(/return quantity for tea/i), { target: { value: "1" } });
  fireEvent.change(screen.getByLabelText("Reason for the return"), { target: { value: "Broken cup" } });
  fireEvent.click(screen.getByRole("button", { name: "Request refund" }));

  await waitFor(() =>
    expect(vi.mocked(createPosRefund)).toHaveBeenCalledWith("t", "sale-1", {
      reason: "Broken cup",
      receipt_id: "receipt-1",
      lines: [{ sale_line_id: "l1", quantity: "1.0000" }],
    }),
  );

  fireEvent.click(await screen.findByRole("button", { name: "Approve" }));
  await waitFor(() => expect(vi.mocked(decidePosRefund)).toHaveBeenCalledWith("t", "refund-1", true));
});

test("polls held sales so other terminals' updates show up", async () => {
  vi.useFakeTimers();
  try {
    renderWithQuery(<Pos token="t" />);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    const before = vi.mocked(listHeldSales).mock.calls.length;
    await act(async () => {
      await vi.advanceTimersByTimeAsync(15_000);
    });
    expect(vi.mocked(listHeldSales).mock.calls.length).toBeGreaterThan(before);
  } finally {
    vi.useRealTimers();
  }
});

test("applies a discount before charging", async () => {
  vi.mocked(applyPosDiscount).mockClear();
  vi.mocked(takePosPayment).mockClear();
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /tea/i }));
  fireEvent.change(screen.getByLabelText("Discount"), { target: { value: "0.5" } });
  fireEvent.click(screen.getByRole("button", { name: /charge/i }));

  await waitFor(() => expect(vi.mocked(applyPosDiscount)).toHaveBeenCalledWith("t", "sale-1", "0.50"));
  await waitFor(() =>
    expect(vi.mocked(takePosPayment)).toHaveBeenCalledWith("t", "sale-1", expect.objectContaining({ amount: "1.50" })),
  );
});

test("voids a parked sale after confirmation", async () => {
  renderWithQuery(<Pos token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: "Void" }));
  const dialog = await screen.findByRole("dialog");
  fireEvent.click(within(dialog).getByRole("button", { name: "Void" }));
  await waitFor(() => expect(vi.mocked(voidPosSale)).toHaveBeenCalledWith("t", "sale-1"));
});

test("creates a product from the POS products section", async () => {
  renderWithQuery(<Pos token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: "New item" }));
  const form = document.getElementById("pos-new-item")!;
  await waitFor(() => expect(within(form).getByRole("option", { name: "Main Bar — BAR" })).toBeInTheDocument());
  fireEvent.change(within(form).getByLabelText("Code"), { target: { value: "CAKE" } });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Cake" } });
  fireEvent.change(within(form).getByRole("combobox", { name: "Outlet" }), { target: { value: "out-1" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create item" }));
  await waitFor(() => expect(vi.mocked(createMenuItem)).toHaveBeenCalledTimes(1));
  expect(vi.mocked(createMenuItem).mock.calls[0][1]).toMatchObject({
    code: "CAKE",
    name: "Cake",
    property_id: "prop-1",
    outlet_id: "out-1",
  });
});

test("enters the tender amount with the on-screen keypad", async () => {
  renderWithQuery(<Pos token="t" />);
  const grid = await screen.findByRole("region", { name: "Products" });
  fireEvent.click(within(grid).getByRole("button", { name: /espresso/i }));
  fireEvent.click(screen.getByRole("button", { name: "Keypad" }));
  const keypad = screen.getByRole("group", { name: "Keypad" });
  fireEvent.click(within(keypad).getByRole("button", { name: "1" }));
  fireEvent.click(within(keypad).getByRole("button", { name: "2" }));
  fireEvent.click(within(keypad).getByRole("button", { name: "." }));
  fireEvent.click(within(keypad).getByRole("button", { name: "5" }));
  expect(screen.getByLabelText("Amount tendered")).toHaveValue("12.5");
  fireEvent.click(within(keypad).getByRole("button", { name: "Backspace" }));
  expect(screen.getByLabelText("Amount tendered")).toHaveValue("12.");
  fireEvent.click(within(keypad).getByRole("button", { name: "Clear" }));
  expect(screen.getByLabelText("Amount tendered")).toHaveValue("");
});
