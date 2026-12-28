import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { listAccountingBooks, listFinancePayments } from "../api";
import { Finance } from "./Finance";

vi.mock("../api", () => ({
  listJournalEntries: vi.fn().mockResolvedValue([]),
  listApInvoices: vi.fn().mockResolvedValue([]),
  listFinancePayments: vi.fn(),
  listAccountingBooks: vi.fn(),
  listFinancialPeriods: vi.fn().mockResolvedValue([]),
  listAccounts: vi.fn().mockResolvedValue([]),
  listLegalEntities: vi.fn().mockResolvedValue([]),
  listSuppliers: vi.fn().mockResolvedValue([]),
  listProperties: vi.fn().mockResolvedValue([]),
  createJournalEntry: vi.fn(),
  postJournalEntry: vi.fn(),
  createApInvoice: vi.fn(),
  recordFinancePayment: vi.fn(),
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Finance token="t" />
    </QueryClientProvider>,
  );
}

test("shows one inline error for failed accounting books without misleading empty actions", async () => {
  vi.mocked(listAccountingBooks).mockRejectedValueOnce(new Error("Books unavailable"));
  vi.mocked(listFinancePayments).mockResolvedValue([]);
  renderPage();
  expect(await screen.findAllByText("Books unavailable")).toHaveLength(1);
  expect(screen.queryByText("No active accounting books configured.")).not.toBeInTheDocument();
  expect(screen.queryByText("Open Property Management")).not.toBeInTheDocument();
});

test("shows retryable error states for failed tables", async () => {
  vi.mocked(listAccountingBooks).mockResolvedValue([]);
  vi.mocked(listFinancePayments).mockRejectedValueOnce(new Error("Payments unavailable"));
  renderPage();
  expect(await screen.findByText("Payments unavailable")).toBeInTheDocument();
  expect(screen.getAllByRole("button", { name: "Try again" }).length).toBeGreaterThanOrEqual(1);
  expect(screen.queryByText("No payments yet")).not.toBeInTheDocument();
});

test("labels journal and payment fields, humanizes payment codes and uses the verified new journal label", async () => {
  vi.mocked(listAccountingBooks).mockResolvedValue([]);
  vi.mocked(listFinancePayments).mockResolvedValue([
    {
      id: "p1",
      payment_type: "ap_invoice",
      direction: "outbound",
      amount: "125.5000",
      status: "completed",
    },
  ]);
  renderPage();
  expect(screen.getByRole("button", { name: "New balanced journal" })).toBeInTheDocument();
  expect(screen.getByLabelText("Posting date")).toBeInTheDocument();
  expect(screen.getByLabelText("Debit amount")).toHaveValue("0");
  expect(screen.getByLabelText("Credit amount")).toHaveValue("0");
  expect(screen.getByLabelText("Invoice date")).toBeInTheDocument();
  expect(screen.getByLabelText("Total amount")).toHaveValue("0");
  expect(await screen.findByText("Ap Invoice")).toBeInTheDocument();
  expect(screen.getByText("Outbound")).toBeInTheDocument();
  expect(screen.getByText(/125\.50/)).toBeInTheDocument();
});
