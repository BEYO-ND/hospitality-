import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { createApInvoice, createJournalEntry, postJournalEntry } from "../api";
import { Finance } from "./Finance";

vi.mock("../api", () => ({
  listJournalEntries: vi
    .fn()
    .mockResolvedValue([
      { id: "j1", journal_number: "JE-1", posting_date: "2026-12-18", status: "draft", source_module: "ui" },
    ]),
  listApInvoices: vi
    .fn()
    .mockResolvedValue([
      { id: "ap1", invoice_number: "AP-1", total: "100.0000", balance: "40.0000", status: "partially_paid" },
    ]),
  listFinancePayments: vi.fn().mockResolvedValue([]),
  listAccountingBooks: vi
    .fn()
    .mockResolvedValue([{ id: "book-1", code: "MAIN", name: "Main ledger", status: "active" }]),
  listFinancialPeriods: vi.fn().mockResolvedValue([
    {
      id: "period-1",
      accounting_book_id: "book-1",
      year: 2026,
      month: 12,
      start_date: "2026-12-01",
      end_date: "2026-12-31",
      status: "open",
    },
  ]),
  listAccounts: vi.fn().mockResolvedValue([
    { id: "acc-1", code: "1000", name: "Cash", account_type: "asset", status: "active" },
    { id: "acc-2", code: "4000", name: "Room revenue", account_type: "revenue", status: "active" },
  ]),
  listLegalEntities: vi
    .fn()
    .mockResolvedValue([{ id: "entity-1", code: "LE1", legal_name: "Horizon Resorts Ltd", status: "active" }]),
  listSuppliers: vi.fn().mockResolvedValue([{ id: "sup-1", code: "SUP1", name: "Fresh Foods Ltd", status: "active" }]),
  listProperties: vi.fn().mockResolvedValue([{ id: "prop-1", code: "P1", name: "Grand Horizon" }]),
  createJournalEntry: vi.fn().mockResolvedValue({
    id: "j2",
    journal_number: "JE-2",
    posting_date: "2026-12-18",
    status: "draft",
    source_module: "ui",
  }),
  postJournalEntry: vi.fn().mockResolvedValue({
    id: "j1",
    journal_number: "JE-1",
    posting_date: "2026-12-18",
    status: "posted",
    source_module: "ui",
  }),
  createApInvoice: vi.fn().mockResolvedValue({ id: "ap2", balance: "10.0000", status: "open" }),
  recordFinancePayment: vi.fn().mockResolvedValue({ id: "p1", amount: "10.0000", status: "approved" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists journals, AP invoices and posts a draft", async () => {
  renderWithQuery(<Finance token="t" />);
  expect(await screen.findByText("JE-1")).toBeInTheDocument();
  expect(await screen.findByText("AP-1")).toBeInTheDocument();
  expect(screen.getAllByText(/40\.00/).length).toBeGreaterThan(0);

  fireEvent.click(screen.getByRole("button", { name: /^post$/i }));
  await waitFor(() => expect(vi.mocked(postJournalEntry)).toHaveBeenCalledWith("t", "j1"));
});

test("creates a balanced journal using human-readable account and period dropdowns", async () => {
  renderWithQuery(<Finance token="t" />);
  await screen.findByText("JE-1");
  const journalForm = within(document.getElementById("new-journal")!);
  expect((await screen.findAllByRole("option", { name: "1000 — Cash" })).length).toBeGreaterThan(0);

  fireEvent.change(journalForm.getByRole("combobox", { name: "Accounting book" }), { target: { value: "book-1" } });
  expect(
    (await screen.findAllByRole("option", { name: /2026-12 \(2026-12-01 → 2026-12-31\)/ })).length,
  ).toBeGreaterThan(0);
  fireEvent.change(journalForm.getByRole("combobox", { name: "Financial period" }), {
    target: { value: "period-1" },
  });
  fireEvent.change(document.getElementById("new-journal")!.querySelector('input[type="date"]')!, {
    target: { value: "2026-12-18" },
  });
  fireEvent.change(journalForm.getByRole("combobox", { name: "Debit account" }), { target: { value: "acc-1" } });
  fireEvent.change(journalForm.getByLabelText("Debit amount"), { target: { value: "100.0000" } });
  fireEvent.change(journalForm.getByRole("combobox", { name: "Credit account" }), { target: { value: "acc-2" } });
  fireEvent.change(journalForm.getByLabelText("Credit amount"), { target: { value: "50.0000" } });

  expect(journalForm.getByText(/must match/i)).toBeInTheDocument();
  expect(journalForm.getByRole("button", { name: /create journal/i })).toBeDisabled();

  fireEvent.change(journalForm.getByLabelText("Credit amount"), { target: { value: "100.0000" } });
  expect(journalForm.getByText(/balanced/i)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /create journal/i }));

  await waitFor(() => expect(vi.mocked(createJournalEntry)).toHaveBeenCalledTimes(1));
  const payload = vi.mocked(createJournalEntry).mock.calls[0][1];
  expect(payload.accounting_book_id).toBe("book-1");
  expect(payload.lines).toHaveLength(2);
  expect(payload.lines[0].debit_amount).toBe("100.0000");
  expect(payload.lines[1].credit_amount).toBe("100.0000");
});

test("creates an AP invoice via named suppliers, entities and books", async () => {
  renderWithQuery(<Finance token="t" />);
  await screen.findByText("AP-1");
  const apForm = within(document.getElementById("new-ap-invoice")!);
  expect((await screen.findAllByRole("option", { name: "Fresh Foods Ltd — SUP1" })).length).toBeGreaterThan(0);

  fireEvent.change(apForm.getByRole("combobox", { name: "Property" }), { target: { value: "prop-1" } });
  fireEvent.change(apForm.getByRole("combobox", { name: "Legal entity" }), { target: { value: "entity-1" } });
  fireEvent.change(apForm.getByRole("combobox", { name: "Accounting book" }), { target: { value: "book-1" } });
  fireEvent.change(apForm.getByRole("combobox", { name: "Supplier" }), { target: { value: "sup-1" } });
  fireEvent.change(apForm.getByPlaceholderText("Invoice number"), { target: { value: "AP-2" } });
  fireEvent.change(document.getElementById("new-ap-invoice")!.querySelector('input[type="date"]')!, {
    target: { value: "2026-12-18" },
  });
  fireEvent.change(screen.getByPlaceholderText("Total amount"), { target: { value: "25.0000" } });

  fireEvent.click(apForm.getByRole("button", { name: /create ap invoice/i }));
  await waitFor(() => expect(vi.mocked(createApInvoice)).toHaveBeenCalledTimes(1));
  expect(vi.mocked(createApInvoice).mock.calls[0][1].invoice_number).toBe("AP-2");
  expect(vi.mocked(createApInvoice).mock.calls[0][1].supplier_id).toBe("sup-1");
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Finance token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
