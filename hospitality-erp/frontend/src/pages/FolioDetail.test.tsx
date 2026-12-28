import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, vi } from "vitest";
import {
  applyDeposit,
  approveRefund,
  getFolio,
  getPermissions,
  listFolios,
  postFolioPayment,
  processRefund,
  recordFolioDeposit,
  requestFolioRefund,
  voidFolioLine,
  type FolioDetail,
  type FolioRefundDetail,
  type FolioSummaryRow,
} from "../api";
import { expectNoA11yViolations } from "../test/axe";
import { FolioDetailPage } from "./FolioDetail";

vi.mock("../api", () => ({
  listFolios: vi.fn(),
  getFolio: vi.fn(),
  getPermissions: vi.fn(),
  postFolioPayment: vi.fn(),
  recordFolioDeposit: vi.fn(),
  applyDeposit: vi.fn(),
  requestFolioRefund: vi.fn(),
  approveRefund: vi.fn(),
  processRefund: vi.fn(),
  voidFolioLine: vi.fn(),
}));

const PERMISSIONS = [
  "guests.folio.read",
  "guests.payment.record",
  "guests.deposit.apply",
  "guests.folio.void_line",
  "guests.refund.request",
  "guests.refund.approve",
  "finance.refund.process",
];

const openSummary: FolioSummaryRow = {
  id: "f1",
  code: "FOL-1",
  status: "open",
  guest_profile_id: "g1",
  guest_name: "Ada Guest",
  reservation_id: "r1",
  reservation_code: "RES-100",
  property_id: "prop1",
  property_code: "GH",
  property_name: "Grand Horizon",
  balance: "100.0000",
  opened_at: "2026-12-20T10:00:00Z",
};

const closedSummary: FolioSummaryRow = {
  ...openSummary,
  id: "f2",
  code: "FOL-2",
  status: "closed",
  guest_name: "Grace Guest",
};

const baseDetail: FolioDetail = {
  folio: { id: "f1", code: "FOL-1", status: "open", opened_at: "2026-12-20T10:00:00Z" },
  guest_profile_id: "g1",
  guest_name: "Ada Guest",
  reservation_code: "RES-100",
  property_code: "GH",
  property_name: "Grand Horizon",
  balance: "100.0000",
  lines: [
    {
      id: "l1",
      line_type: "room_charge",
      description: "Room charge RES-100",
      quantity: "1.0000",
      unit_amount: "100.0000",
      amount: "100.0000",
      status: "active",
      reversal_of_line_id: null,
      created_at: "2026-12-20T10:05:00Z",
    },
    {
      id: "l2",
      line_type: "minibar",
      description: "Minibar water",
      quantity: "1.0000",
      unit_amount: "10.0000",
      amount: "10.0000",
      status: "active",
      reversal_of_line_id: null,
      created_at: "2026-12-20T11:00:00Z",
    },
    {
      id: "l3",
      line_type: "reversal",
      description: "Reversal of Minibar water",
      quantity: "1.0000",
      unit_amount: "10.0000",
      amount: "-10.0000",
      status: "active",
      reversal_of_line_id: "l2",
      created_at: "2026-12-20T11:05:00Z",
    },
  ],
  payments: [
    {
      id: "p1",
      method: "cash",
      amount: "100.0000",
      status: "captured",
      paid_at: "2026-12-21T09:00:00Z",
      reference: "CASH-1",
      deposit_id: null,
    },
  ],
  deposits: [
    {
      id: "d1",
      amount: "50.0000",
      method: "cash",
      status: "held",
      received_at: "2026-12-20T09:00:00Z",
      reference: "DEP-1",
      deposit_policy_code: "STD",
      applied_at: null,
    },
  ],
  refunds: [],
};

const closedDetail: FolioDetail = {
  ...baseDetail,
  folio: { ...baseDetail.folio, id: "f2", code: "FOL-2", status: "closed" },
  guest_name: "Grace Guest",
};

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(listFolios).mockResolvedValue([openSummary]);
  vi.mocked(getPermissions).mockResolvedValue(PERMISSIONS);
  vi.mocked(getFolio).mockResolvedValue(baseDetail);
  vi.mocked(postFolioPayment).mockResolvedValue({ payment_id: "p-new", balance: "60.0000" });
  vi.mocked(recordFolioDeposit).mockResolvedValue({
    id: "d-new",
    amount: "30.0000",
    method: "cash",
    status: "held",
    deposit_policy_code: "STD",
    received_at: "2026-12-21T10:00:00Z",
  });
  vi.mocked(applyDeposit).mockResolvedValue({ id: "d1", status: "applied", applied_at: "2026-12-21T10:05:00Z" });
  vi.mocked(requestFolioRefund).mockResolvedValue({
    id: "r1",
    status: "pending",
    amount: "25.0000",
    approval_id: "a1",
  });
  vi.mocked(approveRefund).mockResolvedValue({ id: "r1", status: "approved" });
  vi.mocked(processRefund).mockResolvedValue({
    id: "r1",
    status: "processed",
    processed_at: "2026-12-21T12:00:00Z",
  });
  vi.mocked(voidFolioLine).mockResolvedValue({ id: "reversal-1", line_type: "reversal", amount: "-100.0000" });
});

test("auto-selects the open folio and shows human-readable details", async () => {
  const print = vi.fn();
  vi.stubGlobal("print", print);
  try {
    renderWithQuery(<FolioDetailPage token="t" />);

    expect(await screen.findByRole("option", { name: /FOL-1 · Ada Guest/ })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: /FOL-1 · Ada Guest.*Open/ })).toBeInTheDocument();
    expect(await screen.findByText("Room charge RES-100")).toBeInTheDocument();
    expect(screen.getAllByText(/Grand Horizon/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/RES-100/).length).toBeGreaterThan(0);
    expect(screen.getAllByText("Cash").length).toBeGreaterThan(0);
    expect(screen.getByText("STD")).toBeInTheDocument();
    expect(screen.getAllByText((_, el) => el?.textContent?.replace(/\s/g, " ").includes("100.00") ?? false).length).toBeGreaterThan(0);
    expect(screen.getByText("Reversed")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /print/i }));
    expect(print).toHaveBeenCalledTimes(1);
  } finally {
    vi.unstubAllGlobals();
  }
});

test("switches to a closed folio and renders it read-only", async () => {
  vi.mocked(listFolios).mockResolvedValue([openSummary, closedSummary]);
  vi.mocked(getFolio).mockImplementation(async (_token, id) => (id === "f2" ? closedDetail : baseDetail));

  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  fireEvent.change(screen.getByRole("combobox", { name: "Choose a folio" }), { target: { value: "f2" } });

  expect(await screen.findByText(/This folio is closed/i)).toBeInTheDocument();
  expect(screen.getAllByText("Grace Guest").length).toBeGreaterThan(0);
  expect(screen.queryByRole("button", { name: /^record payment$/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /^record deposit$/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /void room charge/i })).not.toBeInTheDocument();
});

test("records a payment and optimistically updates the balance while pending", async () => {
  vi.mocked(postFolioPayment).mockReturnValue(new Promise(() => {}));
  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  fireEvent.change(screen.getByLabelText(/payment amount/i), { target: { value: "40" } });
  fireEvent.click(screen.getByRole("button", { name: /^pay$/i }));

  await waitFor(() =>
    expect(vi.mocked(postFolioPayment)).toHaveBeenCalledWith("t", "f1", {
      method: "cash",
      amount: "40",
      idempotency_key: expect.any(String),
    }),
  );
  expect(await screen.findByText("pending")).toBeInTheDocument();
  expect(screen.getAllByText((_, el) => el?.textContent?.replace(/\s/g, " ").includes("60.00") ?? false).length).toBeGreaterThan(0);
});

test("records a deposit and applies it to the folio after confirmation", async () => {
  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  fireEvent.change(screen.getByLabelText(/deposit amount/i), { target: { value: "30" } });
  fireEvent.change(screen.getByLabelText(/reference \(optional\)/i), { target: { value: "DEP-2" } });
  fireEvent.click(screen.getByRole("button", { name: /^record deposit$/i }));

  await waitFor(() =>
    expect(vi.mocked(recordFolioDeposit)).toHaveBeenCalledWith("t", "f1", {
      method: "cash",
      amount: "30",
      reference: "DEP-2",
    }),
  );

  fireEvent.click(screen.getByRole("button", { name: /apply deposit of/i }));
  expect(await screen.findByRole("heading", { name: "Apply deposit to folio?" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Apply deposit" }));

  await waitFor(() => expect(vi.mocked(applyDeposit)).toHaveBeenCalledWith("t", "d1"));
});

test("voids a line after confirmation and blocks voiding reversed lines", async () => {
  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  expect(screen.queryByRole("button", { name: /void minibar water/i })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /void room charge res-100/i }));

  expect(await screen.findByRole("heading", { name: "Void this charge?" })).toBeInTheDocument();
  expect(screen.getByText(/reversing entry of/i)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Void line" }));

  await waitFor(() => expect(vi.mocked(voidFolioLine)).toHaveBeenCalledWith("t", "f1", "l1"));
});

test("requests, approves and processes a refund with a finance reference", async () => {
  const refunds: FolioRefundDetail[] = [];
  vi.mocked(getFolio).mockImplementation(async () => ({ ...baseDetail, refunds: [...refunds] }));
  vi.mocked(requestFolioRefund).mockImplementation(async (_token, _folioId, body) => {
    const created: FolioRefundDetail = {
      id: "r1",
      amount: body.amount,
      reason: body.reason,
      status: "pending",
      payment_id: body.payment_id ?? null,
      deposit_id: body.deposit_id ?? null,
      created_at: "2026-12-21T11:00:00Z",
      finance_reference: null,
      processed_at: null,
    };
    refunds.push(created);
    return { id: "r1", status: "pending", amount: body.amount, approval_id: "a1" };
  });
  vi.mocked(approveRefund).mockImplementation(async (_token, _refundId, approve) => {
    refunds[0] = { ...refunds[0], status: approve ? "approved" : "rejected" };
    return { id: "r1", status: approve ? "approved" : "rejected" };
  });
  vi.mocked(processRefund).mockImplementation(async (_token, _refundId, financeReference) => {
    refunds[0] = {
      ...refunds[0],
      status: "processed",
      finance_reference: financeReference,
      processed_at: "2026-12-21T12:00:00Z",
    };
    return { id: "r1", status: "processed", processed_at: "2026-12-21T12:00:00Z" };
  });

  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  fireEvent.change(screen.getByRole("combobox", { name: "Refund from" }), {
    target: { value: "payment:p1" },
  });
  fireEvent.change(screen.getByLabelText(/refund amount/i), { target: { value: "25" } });
  fireEvent.change(screen.getByLabelText(/reason for refund/i), { target: { value: "Service recovery" } });
  fireEvent.click(screen.getByRole("button", { name: "Request refund" }));

  await waitFor(() =>
    expect(vi.mocked(requestFolioRefund)).toHaveBeenCalledWith("t", "f1", {
      payment_id: "p1",
      amount: "25",
      reason: "Service recovery",
    }),
  );

  fireEvent.click(await screen.findByRole("button", { name: /approve refund of/i }));
  expect(await screen.findByRole("heading", { name: "Approve refund?" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Approve refund" }));
  await waitFor(() => expect(vi.mocked(approveRefund)).toHaveBeenCalledWith("t", "r1", true));

  fireEvent.click(await screen.findByRole("button", { name: /process refund of/i }));
  expect(await screen.findByRole("heading", { name: "Process refund" })).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText(/finance reference/i), { target: { value: "PAY-999" } });
  fireEvent.click(screen.getByRole("button", { name: "Process refund" }));

  await waitFor(() => expect(vi.mocked(processRefund)).toHaveBeenCalledWith("t", "r1", "PAY-999"));
});

test("validates refund amounts against the refundable balance", async () => {
  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  fireEvent.change(screen.getByRole("combobox", { name: "Refund from" }), {
    target: { value: "payment:p1" },
  });
  fireEvent.change(screen.getByLabelText(/refund amount/i), { target: { value: "150" } });
  expect(await screen.findByText(/Amount exceeds the refundable/i)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Request refund" })).toBeDisabled();
});

test("hides write actions when the user lacks write permissions", async () => {
  vi.mocked(getPermissions).mockResolvedValue(["guests.folio.read"]);
  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  expect(screen.queryByRole("button", { name: /^record payment$/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /^record deposit$/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /void room charge/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /apply deposit/i })).not.toBeInTheDocument();
  expect(screen.queryByText("Request a refund")).not.toBeInTheDocument();
});

test("shows a friendly empty state when there are no folios", async () => {
  vi.mocked(listFolios).mockResolvedValue([]);
  renderWithQuery(<FolioDetailPage token="t" />);
  expect(await screen.findByText("No folios yet")).toBeInTheDocument();
});

test("links the guest name to the guest profile when the user can view guests", async () => {
  vi.mocked(getPermissions).mockResolvedValue([...PERMISSIONS, "guests.profile.read"]);
  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  const link = screen.getByRole("link", { name: "Ada Guest" });
  expect(link).toHaveAttribute("href", "#guests?guest=g1");
});

test("opens a folio from a deep link parameter", async () => {
  window.location.hash = "#folio?folio=f2";
  vi.mocked(listFolios).mockResolvedValue([openSummary, closedSummary]);
  vi.mocked(getFolio).mockImplementation(async (_token, id) => (id === "f2" ? closedDetail : baseDetail));

  renderWithQuery(<FolioDetailPage token="t" />);

  expect(await screen.findByText(/This folio is closed/i)).toBeInTheDocument();
  expect(screen.getAllByText("Grace Guest").length).toBeGreaterThan(0);
  expect(vi.mocked(getFolio)).toHaveBeenCalledWith("t", "f2");
});

test("renders subheadings as styled headings and row actions at touch-friendly size", async () => {
  renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");

  const headings = screen.getAllByRole("heading", { level: 3 });
  expect(headings.map((heading) => heading.textContent)).toEqual(["Lines", "Payments", "Deposits", "Refunds"]);
  for (const heading of headings) {
    expect(heading).toHaveClass("text-sm", "font-semibold", "text-ink");
  }
  expect(screen.getByRole("button", { name: /void room charge/i })).toHaveClass("min-h-10");
  expect(screen.getByRole("button", { name: /apply deposit of/i })).toHaveClass("min-h-10");
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<FolioDetailPage token="t" />);
  await screen.findByText("Room charge RES-100");
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
