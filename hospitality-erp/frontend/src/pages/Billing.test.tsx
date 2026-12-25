import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { applySubscriptionChange, createSubscription, issueSaasInvoice, lockBillingPeriod } from "../api";
import { Billing } from "./Billing";

vi.mock("../api", () => ({
  listSubscriptions: vi.fn().mockResolvedValue([
    {
      id: "sub-1",
      status: "trial",
      base_amount: "100.0000",
      billing_interval: "monthly",
      plan_id: "plan-1",
      plan_name: "Professional",
      plan_code: "PRO",
    },
  ]),
  listBillingPeriods: vi.fn().mockResolvedValue([{ id: "period-1", year: 2026, month: 12, status: "open" }]),
  listBillingPlans: vi.fn().mockResolvedValue([
    { id: "plan-1", code: "PRO", name: "Professional", description: "", billing_interval: "monthly" },
    { id: "plan-2", code: "ENT", name: "Enterprise", description: "", billing_interval: "annual" },
  ]),
  listBillingModules: vi
    .fn()
    .mockResolvedValue([{ id: "module-1", code: "POS", name: "Point of Sale", description: "", is_core: false }]),
  listProperties: vi
    .fn()
    .mockResolvedValue([{ id: "prop-1", code: "P1", name: "Grand Horizon", property_type: "hotel" }]),
  createSubscription: vi.fn().mockResolvedValue({ id: "sub-2", status: "trial" }),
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

test("lists subscriptions with plan names and billing periods", async () => {
  renderWithQuery(<Billing token="t" />);
  expect(await screen.findByText("Professional")).toBeInTheDocument();
  expect(screen.getByText(/100\.00/)).toBeInTheDocument();
  expect(await screen.findByText("2026-12")).toBeInTheDocument();
});

test("creates a subscription by choosing a plan and applying module and property fees", async () => {
  renderWithQuery(<Billing token="t" />);
  expect(await screen.findByRole("option", { name: "Enterprise — ENT" })).toBeInTheDocument();

  fireEvent.change(screen.getByRole("combobox", { name: "Billing plan" }), { target: { value: "plan-2" } });
  expect(screen.getByRole("combobox", { name: "Billing interval" })).toHaveValue("annual");
  fireEvent.change(screen.getByPlaceholderText("Base amount"), { target: { value: "250.0000" } });
  fireEvent.click(screen.getByRole("button", { name: /create subscription/i }));
  await waitFor(() =>
    expect(vi.mocked(createSubscription)).toHaveBeenCalledWith("t", {
      plan_id: "plan-2",
      billing_interval: "annual",
      base_amount: "250.0000",
      currency_code: "LKR",
      start_date: expect.any(String),
    }),
  );

  fireEvent.click((await screen.findAllByRole("button", { name: /^select$/i }))[0]);
  expect(await screen.findByRole("option", { name: "Point of Sale — POS" })).toBeInTheDocument();
  expect(screen.getByRole("option", { name: "Grand Horizon — P1" })).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Module" }), { target: { value: "module-1" } });
  fireEvent.change(screen.getByLabelText("Module fee"), { target: { value: "20.0000" } });
  fireEvent.click(screen.getByRole("button", { name: /enable module/i }));
  await waitFor(() =>
    expect(vi.mocked(applySubscriptionChange)).toHaveBeenCalledWith("t", "sub-1", {
      change_type: "module_toggle",
      to_value: { module_id: "module-1", fee_amount: "20.0000", is_enabled: true },
    }),
  );
});

test("locks an open period and issues an invoice for the selected subscription", async () => {
  renderWithQuery(<Billing token="t" />);
  const selects = await screen.findAllByRole("button", { name: /^select$/i });
  fireEvent.click(selects[0]);
  fireEvent.click(screen.getByRole("button", { name: /^select$/i }));
  expect(screen.getByRole("button", { name: /^close$/i })).toBeDisabled();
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
