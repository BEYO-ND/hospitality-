import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { beforeEach, vi } from "vitest";
import { approvePayrollRun, calculatePayrollRun, createPayrollRun, listPayrollRuns, postPayrollRun } from "../api";
import { formatDate } from "../lib/format";
import { Hr } from "./Hr";

vi.mock("../api", () => ({
  listPayrollRuns: vi.fn(),
  listLegalEntities: vi
    .fn()
    .mockResolvedValue([{ id: "entity-1", code: "LE1", legal_name: "Horizon Resorts Ltd", status: "active" }]),
  listAccountingBooks: vi.fn().mockResolvedValue([{ id: "book-1", code: "MAIN", name: "Main ledger", status: "active" }]),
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
  listJournalEntries: vi.fn().mockResolvedValue([
    { id: "j1", journal_number: "JE-1", posting_date: "2026-12-20", status: "posted", source_module: "payroll" },
    { id: "j2", journal_number: "JE-2", posting_date: "2026-12-21", status: "draft", source_module: "payroll" },
  ]),
  createPayrollRun: vi
    .fn()
    .mockResolvedValue({ id: "run-2", run_number: "PAY-2", status: "draft", total_net: "0.0000" }),
  calculatePayrollRun: vi.fn(),
  approvePayrollRun: vi.fn(),
  postPayrollRun: vi.fn(),
}));

let runStatus = "draft";

beforeEach(() => {
  runStatus = "draft";
  vi.mocked(listPayrollRuns).mockImplementation(async () => [
    { id: "run-1", run_number: "PAY-1", status: runStatus, total_net: "3100.0000" },
  ]);
  vi.mocked(calculatePayrollRun).mockImplementation(async () => {
    runStatus = "calculated";
    return {
      id: "run-1",
      run_number: "PAY-1",
      status: "calculated",
      total_net: "3100.0000",
      total_gross: "3100.0000",
      total_deductions: "0.0000",
    };
  });
  vi.mocked(approvePayrollRun).mockImplementation(async () => {
    runStatus = "approved";
    return { id: "run-1", run_number: "PAY-1", status: "approved", total_net: "3100.0000" };
  });
  vi.mocked(postPayrollRun).mockImplementation(async () => {
    runStatus = "posted";
    return { id: "run-1", run_number: "PAY-1", status: "posted", total_net: "3100.0000" };
  });
});

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists payroll runs and drives calculate, approve and post via a named journal", async () => {
  renderWithQuery(<Hr token="t" />);
  expect(await screen.findByText("PAY-1")).toBeInTheDocument();
  expect(screen.getByText(/3,100\.00/)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /^select$/i }));
  fireEvent.click(screen.getByRole("button", { name: /calculate/i }));
  await waitFor(() => expect(vi.mocked(calculatePayrollRun)).toHaveBeenCalledWith("t", "run-1"));

  await waitFor(() => expect(screen.getByRole("button", { name: /approve/i })).toBeEnabled());
  fireEvent.click(screen.getByRole("button", { name: /approve/i }));
  await waitFor(() => expect(vi.mocked(approvePayrollRun)).toHaveBeenCalledWith("t", "run-1"));

  expect(await screen.findByRole("option", { name: "JE-1 · 2026-12-20" })).toBeInTheDocument();
  expect(screen.queryByRole("option", { name: /JE-2/ })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: /^post$/i })).toBeDisabled();
  fireEvent.change(screen.getByRole("combobox", { name: "Posted journal entry" }), { target: { value: "j1" } });
  fireEvent.click(screen.getByRole("button", { name: /^post$/i }));
  await waitFor(() => expect(vi.mocked(postPayrollRun)).toHaveBeenCalledWith("t", "run-1", "j1"));
});

test("creates a payroll run using named entity, book and period with auto-filled dates", async () => {
  renderWithQuery(<Hr token="t" />);
  expect(await screen.findByRole("option", { name: "Horizon Resorts Ltd — LE1" })).toBeInTheDocument();

  fireEvent.change(screen.getByRole("combobox", { name: "Legal entity" }), { target: { value: "entity-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Accounting book" }), { target: { value: "book-1" } });
  const periodLabel = `2026-12 (${formatDate("2026-12-01")} → ${formatDate("2026-12-31")})`;
  expect(await screen.findByRole("option", { name: periodLabel })).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Financial period" }), {
    target: { value: "period-1" },
  });
  expect(screen.getByLabelText("Period start")).toHaveValue("2026-12-01");
  expect(screen.getByLabelText("Period end")).toHaveValue("2026-12-31");

  fireEvent.click(screen.getByRole("button", { name: /create run/i }));
  await waitFor(() => expect(vi.mocked(createPayrollRun)).toHaveBeenCalledTimes(1));
  expect(vi.mocked(createPayrollRun).mock.calls[0][1]).toEqual({
    legal_entity_id: "entity-1",
    accounting_book_id: "book-1",
    financial_period_id: "period-1",
    period_start: "2026-12-01",
    period_end: "2026-12-31",
  });
});

test("disables calculate and approve for an already approved run", async () => {
  runStatus = "approved";
  renderWithQuery(<Hr token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  expect(screen.getByRole("button", { name: /calculate/i })).toBeDisabled();
  expect(screen.getByRole("button", { name: /approve/i })).toBeDisabled();
  fireEvent.change(screen.getByRole("combobox", { name: "Posted journal entry" }), { target: { value: "j1" } });
  expect(screen.getByRole("button", { name: /^post$/i })).toBeEnabled();
});

test("shows an error state with retry when payroll runs fail to load", async () => {
  vi.mocked(listPayrollRuns).mockRejectedValueOnce(new Error("Runs unavailable"));
  renderWithQuery(<Hr token="t" />);
  expect(await screen.findByText("Runs unavailable")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  expect(screen.queryByText("No payroll runs yet")).not.toBeInTheDocument();
});

test("labels period start and end fields", async () => {
  renderWithQuery(<Hr token="t" />);
  expect(await screen.findByLabelText("Period start")).toBeInTheDocument();
  expect(screen.getByLabelText("Period end")).toBeInTheDocument();
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Hr token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
