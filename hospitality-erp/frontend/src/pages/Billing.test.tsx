import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { applySubscriptionChange, issueSaasInvoice, lockBillingPeriod } from "../api";
import { Billing } from "./Billing";

vi.mock("../api", () => ({
  listSubscriptions: vi
    .fn()
    .mockResolvedValue([{ id: "sub-1", status: "trial", base_amount: "100.0000", billing_interval: "monthly" }]),
  listBillingPeriods: vi.fn().mockResolvedValue([{ id: "period-1", year: 2026, month: 12, status: "open" }]),
  createSubscription: vi.fn(),
  applySubscriptionChange: vi.fn().mockResolvedValue({ id: "change-1", change_type: "module_toggle" }),
  createBillingPeriod: vi.fn(),
  lockBillingPeriod: vi.fn().mockResolvedValue({ id: "period-1", year: 2026, month: 12, status: "locked" }),
  closeBillingPeriod: vi.fn(),
  issueSaasInvoice: vi
    .fn()
    .mockResolvedValue({ id: "inv-1", invoice_number: "SI-1", total: "110.0000", status: "issued" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists subscriptions and billing periods", async () => {
  renderWithQuery(<Billing token="t" />);
  expect(await screen.findByText(/100\.00/)).toBeInTheDocument();
  expect(await screen.findByText("2026-12")).toBeInTheDocument();
});

test("applies a module change, locks the period and issues an invoice", async () => {
  renderWithQuery(<Billing token="t" />);
  const selects = await screen.findAllByRole("button", { name: /^select$/i });
  fireEvent.click(selects[0]);

  fireEvent.change(screen.getByPlaceholderText("Module ID"), { target: { value: "module-1" } });
  fireEvent.change(screen.getByPlaceholderText("Module fee"), { target: { value: "20.0000" } });
  fireEvent.click(screen.getByRole("button", { name: /enable module/i }));
  await waitFor(() =>
    expect(vi.mocked(applySubscriptionChange)).toHaveBeenCalledWith("t", "sub-1", {
      change_type: "module_toggle",
      to_value: { module_id: "module-1", fee_amount: "20.0000", is_enabled: true },
    }),
  );

  fireEvent.click(screen.getByRole("button", { name: /^select$/i }));
  fireEvent.click(screen.getByRole("button", { name: /^lock$/i }));
  await waitFor(() => expect(vi.mocked(lockBillingPeriod)).toHaveBeenCalledWith("t", "period-1"));

  fireEvent.change(screen.getByPlaceholderText("Tax rate"), { target: { value: "0.1" } });
  fireEvent.click(screen.getByRole("button", { name: /issue invoice/i }));
  await waitFor(() => expect(vi.mocked(issueSaasInvoice)).toHaveBeenCalledWith("t", "period-1", "sub-1", "0.1"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Billing token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
