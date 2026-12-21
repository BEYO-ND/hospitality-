import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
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
  expect(screen.getByText(/40\.00/)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /^post$/i }));
  await waitFor(() => expect(vi.mocked(postJournalEntry)).toHaveBeenCalledWith("t", "j1"));
});

test("creates a balanced journal from the form", async () => {
  renderWithQuery(<Finance token="t" />);
  await screen.findByText("JE-1");

  const bookInputs = screen.getAllByPlaceholderText("Accounting book ID");
  fireEvent.change(bookInputs[0], { target: { value: "book-1" } });
  fireEvent.change(screen.getByPlaceholderText("Financial period ID"), { target: { value: "period-1" } });
  fireEvent.change(document.querySelector('input[type="date"]')!, { target: { value: "2026-12-18" } });
  fireEvent.change(screen.getByPlaceholderText("Debit account ID"), { target: { value: "acc-1" } });
  fireEvent.change(screen.getByPlaceholderText("Debit amount"), { target: { value: "100.0000" } });
  fireEvent.change(screen.getByPlaceholderText("Credit account ID"), { target: { value: "acc-2" } });
  fireEvent.change(screen.getByPlaceholderText("Credit amount"), { target: { value: "100.0000" } });

  fireEvent.click(screen.getByRole("button", { name: /create journal/i }));
  await waitFor(() => expect(vi.mocked(createJournalEntry)).toHaveBeenCalledTimes(1));
  const payload = vi.mocked(createJournalEntry).mock.calls[0][1];
  expect(payload.accounting_book_id).toBe("book-1");
  expect(payload.lines).toHaveLength(2);
  expect(payload.lines[0].debit_amount).toBe("100.0000");
  expect(payload.lines[1].credit_amount).toBe("100.0000");
});

test("creates an AP invoice", async () => {
  renderWithQuery(<Finance token="t" />);
  await screen.findByText("AP-1");

  const values: Record<string, string> = {
    "Property ID": "prop-1",
    "Legal entity ID": "entity-1",
    "Accounting book ID": "book-1",
    "Supplier ID": "sup-1",
    "Invoice number": "AP-2",
    "Total amount": "25.0000",
  };
  for (const input of screen.getAllByRole("textbox")) {
    const placeholder = input.getAttribute("placeholder") ?? "";
    if (values[placeholder]) {
      fireEvent.change(input, { target: { value: values[placeholder] } });
    }
  }
  const dateInputs = document.querySelectorAll('input[type="date"]');
  fireEvent.change(dateInputs[dateInputs.length - 1], { target: { value: "2026-12-18" } });

  fireEvent.click(screen.getByRole("button", { name: /create ap invoice/i }));
  await waitFor(() => expect(vi.mocked(createApInvoice)).toHaveBeenCalledTimes(1));
  expect(vi.mocked(createApInvoice).mock.calls[0][1].invoice_number).toBe("AP-2");
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Finance token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
