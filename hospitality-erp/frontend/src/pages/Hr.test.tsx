import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { approvePayrollRun, calculatePayrollRun, postPayrollRun } from "../api";
import { Hr } from "./Hr";

vi.mock("../api", () => ({
  listPayrollRuns: vi
    .fn()
    .mockResolvedValue([{ id: "run-1", run_number: "PAY-1", status: "calculated", total_net: "3100.0000" }]),
  createPayrollRun: vi
    .fn()
    .mockResolvedValue({ id: "run-2", run_number: "PAY-2", status: "draft", total_net: "0.0000" }),
  calculatePayrollRun: vi.fn().mockResolvedValue({
    id: "run-1",
    run_number: "PAY-1",
    status: "calculated",
    total_net: "3100.0000",
    total_gross: "3100.0000",
    total_deductions: "0.0000",
  }),
  approvePayrollRun: vi
    .fn()
    .mockResolvedValue({ id: "run-1", run_number: "PAY-1", status: "approved", total_net: "3100.0000" }),
  postPayrollRun: vi
    .fn()
    .mockResolvedValue({ id: "run-1", run_number: "PAY-1", status: "posted", total_net: "3100.0000" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists payroll runs and drives calculate, approve and post", async () => {
  renderWithQuery(<Hr token="t" />);
  expect(await screen.findByText("PAY-1")).toBeInTheDocument();
  expect(screen.getByText(/3,100\.00/)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /^select$/i }));
  fireEvent.click(screen.getByRole("button", { name: /calculate/i }));
  await waitFor(() => expect(vi.mocked(calculatePayrollRun)).toHaveBeenCalledWith("t", "run-1"));

  fireEvent.click(screen.getByRole("button", { name: /approve/i }));
  await waitFor(() => expect(vi.mocked(approvePayrollRun)).toHaveBeenCalledWith("t", "run-1"));

  fireEvent.change(screen.getByPlaceholderText("Posted journal entry ID"), { target: { value: "journal-1" } });
  fireEvent.click(screen.getByRole("button", { name: /^post$/i }));
  await waitFor(() => expect(vi.mocked(postPayrollRun)).toHaveBeenCalledWith("t", "run-1", "journal-1"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Hr token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
