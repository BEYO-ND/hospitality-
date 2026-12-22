import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { addLaundryLine, createLaundryJob, laundryAction } from "../api";
import { Laundry } from "./Laundry";

vi.mock("../api", () => ({
  listLaundryJobs: vi
    .fn()
    .mockResolvedValue([
      { id: "job-1", job_number: "LJ-1", status: "draft", service_mode: "internal", total_cost: "10.0000" },
    ]),
  createLaundryJob: vi.fn().mockResolvedValue({ id: "job-2", job_number: "LJ-2", status: "draft" }),
  addLaundryLine: vi.fn().mockResolvedValue({ id: "line-1", total_cost: "10.0000" }),
  laundryAction: vi.fn().mockResolvedValue({
    id: "job-1",
    job_number: "LJ-1",
    status: "dispatched",
    service_mode: "internal",
    total_cost: "10.0000",
  }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists jobs and creates an outsourced job with a provider", async () => {
  renderWithQuery(<Laundry token="t" />);
  expect(await screen.findByText("LJ-1")).toBeInTheDocument();

  fireEvent.change(screen.getByPlaceholderText("Property ID"), { target: { value: "prop-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Service mode" }), { target: { value: "outsourced" } });
  fireEvent.change(await screen.findByPlaceholderText("Provider ID"), { target: { value: "provider-1" } });
  fireEvent.click(screen.getByRole("button", { name: /create job/i }));
  await waitFor(() =>
    expect(vi.mocked(createLaundryJob)).toHaveBeenCalledWith("t", {
      property_id: "prop-1",
      service_mode: "outsourced",
      job_type: "wash",
      provider_id: "provider-1",
    }),
  );
});

test("adds a line and dispatches the selected job", async () => {
  renderWithQuery(<Laundry token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));

  fireEvent.change(screen.getByPlaceholderText("Linen type ID"), { target: { value: "linen-1" } });
  fireEvent.change(screen.getByPlaceholderText("Quantity"), { target: { value: "5" } });
  fireEvent.change(screen.getByPlaceholderText("Unit cost"), { target: { value: "2" } });
  fireEvent.click(screen.getByRole("button", { name: /add line/i }));
  await waitFor(() =>
    expect(vi.mocked(addLaundryLine)).toHaveBeenCalledWith("t", "job-1", {
      linen_type_id: "linen-1",
      condition_code: "used",
      quantity: "5",
      unit_cost: "2",
    }),
  );

  fireEvent.click(screen.getByRole("button", { name: /dispatch/i }));
  await waitFor(() => expect(vi.mocked(laundryAction)).toHaveBeenCalledWith("t", "job-1", "dispatch"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Laundry token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
