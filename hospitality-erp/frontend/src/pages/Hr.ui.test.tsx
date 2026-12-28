import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import {
  calculatePayrollRun,
  listAccountingBooks,
  listFinancialPeriods,
  listJournalEntries,
  listLegalEntities,
  listPayrollRuns,
  postPayrollRun,
} from "../api";
import { formatDate } from "../lib/format";
import { Hr } from "./Hr";

vi.mock("../api", () => ({
  listPayrollRuns: vi.fn(),
  listLegalEntities: vi.fn(),
  listAccountingBooks: vi.fn(),
  listFinancialPeriods: vi.fn(),
  listJournalEntries: vi.fn(),
  createPayrollRun: vi.fn(),
  calculatePayrollRun: vi.fn(),
  approvePayrollRun: vi.fn(),
  postPayrollRun: vi.fn(),
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Hr token="t" />
    </QueryClientProvider>,
  );
}

function mockHappyData(runStatus = "draft") {
  vi.mocked(listPayrollRuns).mockResolvedValue([
    { id: "run-1", run_number: "PAY-1", status: runStatus, total_net: "100.0000" },
  ]);
  vi.mocked(listLegalEntities).mockResolvedValue([
    { id: "entity-1", code: "LE1", legal_name: "Horizon Resorts Ltd", status: "active" },
  ]);
  vi.mocked(listAccountingBooks).mockResolvedValue([
    { id: "book-1", code: "MAIN", name: "Main ledger", status: "active" },
  ]);
  vi.mocked(listFinancialPeriods).mockResolvedValue([
    {
      id: "period-1",
      accounting_book_id: "book-1",
      year: 2026,
      month: 12,
      start_date: "2026-12-01",
      end_date: "2026-12-31",
      status: "open",
    },
  ]);
  vi.mocked(listJournalEntries).mockResolvedValue([
    { id: "j1", journal_number: "JE-1", posting_date: "2026-12-20", status: "posted", source_module: "payroll" },
  ]);
}

test("gates calculate, approve and post by payroll run status", async () => {
  mockHappyData("approved");
  renderPage();
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  expect(screen.getByRole("button", { name: "Calculate" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Approve" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Post" })).toBeDisabled();
  expect(calculatePayrollRun).not.toHaveBeenCalled();
  expect(postPayrollRun).not.toHaveBeenCalled();
});

test("shows inline errors for lookup and journal failures without misleading empty actions", async () => {
  mockHappyData();
  vi.mocked(listLegalEntities).mockRejectedValueOnce(new Error("Entities unavailable"));
  vi.mocked(listJournalEntries).mockRejectedValueOnce(new Error("Journals unavailable"));
  renderPage();
  expect(await screen.findByText("Entities unavailable")).toBeInTheDocument();
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  expect(await screen.findByText("Journals unavailable")).toBeInTheDocument();
  expect(screen.queryByText("No posted journal entries available")).not.toBeInTheDocument();
  expect(screen.queryByText("Open Finance")).not.toBeInTheDocument();
});

test("labels date fields and formats period option dates", async () => {
  mockHappyData();
  renderPage();
  expect(await screen.findByLabelText("Period start")).toBeInTheDocument();
  expect(screen.getByLabelText("Period end")).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Accounting book" }), { target: { value: "book-1" } });
  const option = `2026-12 (${formatDate("2026-12-01")} → ${formatDate("2026-12-31")})`;
  expect(await screen.findByRole("option", { name: option })).toBeInTheDocument();
});

test("shows a retryable error state when payroll runs fail to load", async () => {
  mockHappyData();
  vi.mocked(listPayrollRuns).mockRejectedValueOnce(new Error("Runs unavailable"));
  renderPage();
  expect(await screen.findByText("Runs unavailable")).toBeInTheDocument();
  expect(await screen.findByRole("button", { name: "Try again" })).toBeInTheDocument();
  expect(screen.queryByText("No payroll runs yet")).not.toBeInTheDocument();
});
