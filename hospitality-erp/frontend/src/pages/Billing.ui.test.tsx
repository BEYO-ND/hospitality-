import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import {
  createSubscription,
  listBillingModules,
  listBillingPeriods,
  listBillingPlans,
  listProperties,
  listSubscriptions,
} from "../api";
import { Billing } from "./Billing";

vi.mock("../api", () => ({
  listSubscriptions: vi.fn(),
  listBillingPeriods: vi.fn(),
  listBillingPlans: vi.fn(),
  listBillingModules: vi.fn(),
  listProperties: vi.fn(),
  createSubscription: vi.fn(),
  applySubscriptionChange: vi.fn(),
  createBillingPeriod: vi.fn(),
  lockBillingPeriod: vi.fn(),
  closeBillingPeriod: vi.fn(),
  issueSaasInvoice: vi.fn(),
}));

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <Billing token="t" />
    </QueryClientProvider>,
  );
}

function mockHappyData() {
  vi.mocked(listSubscriptions).mockResolvedValue([]);
  vi.mocked(listBillingPeriods).mockResolvedValue([]);
  vi.mocked(listBillingPlans).mockResolvedValue([]);
  vi.mocked(listBillingModules).mockResolvedValue([]);
  vi.mocked(listProperties).mockResolvedValue([]);
}

test("shows retryable error states for subscriptions and periods without empty actions", async () => {
  mockHappyData();
  vi.mocked(listSubscriptions).mockRejectedValueOnce(new Error("Subscriptions down"));
  vi.mocked(listBillingPeriods).mockRejectedValueOnce(new Error("Periods down"));
  renderPage();
  expect(await screen.findByText("Subscriptions down")).toBeInTheDocument();
  expect(screen.getByText("Periods down")).toBeInTheDocument();
  expect(screen.getAllByRole("button", { name: "Try again" })).toHaveLength(2);
  expect(screen.queryByText("No subscriptions yet")).not.toBeInTheDocument();
  expect(screen.queryByText("No billing periods yet")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Create the first subscription below." })).not.toBeInTheDocument();
});

test("reports lookup errors inline and suppresses the create-property empty action", async () => {
  mockHappyData();
  vi.mocked(listProperties).mockRejectedValueOnce(new Error("Properties unavailable"));
  vi.mocked(listBillingPlans).mockRejectedValueOnce(new Error("Plans unavailable"));
  renderPage();
  expect(await screen.findByText("Properties unavailable")).toBeInTheDocument();
  expect(screen.getByText("Plans unavailable")).toBeInTheDocument();
  expect(screen.queryByText("No properties found.")).not.toBeInTheDocument();
  expect(screen.queryByText("Create a property")).not.toBeInTheDocument();
});

test("labels prefilled inputs and displays readable option labels", async () => {
  mockHappyData();
  vi.mocked(listBillingPlans).mockResolvedValue([
    { id: "plan-1", code: "PRO", name: "Professional", description: "", billing_interval: "monthly" },
  ]);
  vi.mocked(listBillingPeriods).mockResolvedValue([
    { id: "period-1", year: 2026, month: 12, status: "open" },
  ]);
  renderPage();
  expect(await screen.findByLabelText("Base amount")).toHaveValue("0");
  expect(screen.getByLabelText("Currency")).toHaveValue("LKR");
  expect(screen.getByLabelText("Subscription start date")).toBeInTheDocument();
  expect(screen.getByRole("combobox", { name: "Billing interval" })).toHaveValue("monthly");
  expect(screen.getByRole("option", { name: "Professional — PRO" })).toBeInTheDocument();
  expect(screen.getByLabelText("Year")).toBeInTheDocument();
  expect(screen.getByRole("option", { name: "December" })).toBeInTheDocument();
  expect(screen.getByLabelText("Tax rate")).toHaveValue("0");
});

test("shows mutation errors beside the action", async () => {
  mockHappyData();
  vi.mocked(listBillingPlans).mockResolvedValue([
    { id: "plan-1", code: "PRO", name: "Professional", description: "", billing_interval: "monthly" },
  ]);
  vi.mocked(createSubscription).mockRejectedValueOnce(new Error("Plan limit reached"));
  renderPage();
  expect(await screen.findByRole("option", { name: "Professional — PRO" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Create subscription" })).toBeDisabled();
  fireEvent.change(screen.getByRole("combobox", { name: "Billing plan" }), { target: { value: "plan-1" } });
  expect(screen.getByRole("button", { name: "Create subscription" })).toBeEnabled();
  fireEvent.click(screen.getByRole("button", { name: "Create subscription" }));
  expect((await screen.findAllByText("Plan limit reached")).length).toBeGreaterThan(0);
  await waitFor(() => expect(createSubscription).toHaveBeenCalledTimes(1));
});
