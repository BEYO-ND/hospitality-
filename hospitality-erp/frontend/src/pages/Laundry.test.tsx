import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { addLaundryLine, createLaundryJob, createLinenType, laundryAction, listLaundryJobs } from "../api";
import { useToastStore } from "../components/ui/toast";
import { Laundry } from "./Laundry";

vi.mock("../api", () => ({
  listLaundryJobs: vi
    .fn()
    .mockResolvedValue([
      { id: "job-1", job_number: "LJ-1", status: "draft", service_mode: "internal", total_cost: "10.0000" },
    ]),
  listProperties: vi.fn().mockResolvedValue([{ id: "prop-1", code: "P1", name: "Grand Horizon" }]),
  listLaundryProviders: vi
    .fn()
    .mockResolvedValue([{ id: "provider-1", code: "CLEAN", name: "City Linen Co", status: "active" }]),
  listLinenTypes: vi.fn().mockResolvedValue([{ id: "linen-1", code: "SHEET", name: "Queen sheet", status: "active" }]),
  listInventoryItems: vi.fn().mockResolvedValue([{ id: "item-1", code: "SHEET", name: "Bed Sheet", status: "active", property_id: null, base_uom_id: "u1" }]),
  listLinenConditions: vi.fn().mockResolvedValue([
    { code: "clean", name: "Clean", is_terminal: false, sort_order: 1 },
    { code: "used", name: "Used", is_terminal: false, sort_order: 2 },
    { code: "discarded", name: "Discarded", is_terminal: true, sort_order: 3 },
  ]),
  createLaundryJob: vi.fn().mockResolvedValue({ id: "job-2", job_number: "LJ-2", status: "draft" }),
  createLinenType: vi.fn().mockResolvedValue({ id: "linen-2", code: "TOWEL", name: "Bath Towel", status: "active" }),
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

test("lists jobs and creates an outsourced job using a named provider", async () => {
  renderWithQuery(<Laundry token="t" />);
  expect(await screen.findByText("LJ-1")).toBeInTheDocument();
  expect(await screen.findByRole("option", { name: "Grand Horizon — P1" })).toBeInTheDocument();

  fireEvent.change(screen.getByRole("combobox", { name: "Property" }), { target: { value: "prop-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Service mode" }), { target: { value: "outsourced" } });
  expect(await screen.findByRole("option", { name: "City Linen Co — CLEAN" })).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Laundry provider" }), { target: { value: "provider-1" } });
  fireEvent.click(within(document.getElementById("new-job")!).getByRole("button", { name: /create job/i }));
  await waitFor(() =>
    expect(vi.mocked(createLaundryJob)).toHaveBeenCalledWith("t", {
      property_id: "prop-1",
      service_mode: "outsourced",
      job_type: "wash",
      provider_id: "provider-1",
    }),
  );
});

test("creates a linen type from the laundry screen", async () => {
  renderWithQuery(<Laundry token="t" />);
  await screen.findByText("LJ-1");
  const form = document.getElementById("new-linen-item")!;
  fireEvent.change(within(form).getByLabelText("Code"), { target: { value: "TOWEL" } });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Bath Towel" } });
  await waitFor(() => expect(within(form).getByRole("option", { name: "Bed Sheet — SHEET" })).toBeInTheDocument());
  fireEvent.change(within(form).getByRole("combobox", { name: "Inventory item" }), { target: { value: "item-1" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create linen item" }));
  await waitFor(() => expect(vi.mocked(createLinenType)).toHaveBeenCalledTimes(1));
  expect(vi.mocked(createLinenType).mock.calls[0][1]).toMatchObject({
    code: "TOWEL",
    name: "Bath Towel",
    inventory_item_id: "item-1",
  });
});

test("adds a line with a readable linen type and condition, then dispatches", async () => {
  renderWithQuery(<Laundry token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));

  expect(await screen.findByRole("option", { name: "Queen sheet — SHEET" })).toBeInTheDocument();
  expect(screen.getByRole("option", { name: "Used" })).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox", { name: "Linen type" }), { target: { value: "linen-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Condition code" }), { target: { value: "clean" } });
  fireEvent.change(screen.getByPlaceholderText("Quantity"), { target: { value: "5" } });
  fireEvent.change(screen.getByPlaceholderText("Unit cost"), { target: { value: "2" } });
  fireEvent.click(screen.getByRole("button", { name: /add line/i }));
  await waitFor(() =>
    expect(vi.mocked(addLaundryLine)).toHaveBeenCalledWith("t", "job-1", {
      linen_type_id: "linen-1",
      condition_code: "clean",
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

test("shows added lines, resets the line form and leaves no unsaved changes", async () => {
  let activeBeforeUnload = 0;
  const originalAdd = window.addEventListener.bind(window);
  const originalRemove = window.removeEventListener.bind(window);
  const addSpy = vi
    .spyOn(window, "addEventListener")
    .mockImplementation(((type: string, listener: EventListenerOrEventListenerObject, options?: unknown) => {
      if (type === "beforeunload") activeBeforeUnload += 1;
      return originalAdd(type, listener as EventListener, options as AddEventListenerOptions | boolean | undefined);
    }) as typeof window.addEventListener);
  const removeSpy = vi
    .spyOn(window, "removeEventListener")
    .mockImplementation(((type: string, listener: EventListenerOrEventListenerObject) => {
      if (type === "beforeunload") activeBeforeUnload -= 1;
      return originalRemove(type, listener as EventListener);
    }) as typeof window.removeEventListener);
  const beforeUnload = () => activeBeforeUnload;
  renderWithQuery(<Laundry token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  expect(beforeUnload()).toBe(0);

  fireEvent.change(screen.getByRole("combobox", { name: "Linen type" }), { target: { value: "linen-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Condition code" }), { target: { value: "clean" } });
  fireEvent.change(screen.getByPlaceholderText("Quantity"), { target: { value: "5" } });
  fireEvent.change(screen.getByPlaceholderText("Unit cost"), { target: { value: "2" } });
  expect(beforeUnload()).toBe(1);

  fireEvent.click(screen.getByRole("button", { name: /add line/i }));
  await waitFor(() => expect(vi.mocked(addLaundryLine)).toHaveBeenCalledTimes(1));
  await waitFor(() =>
    expect(useToastStore.getState().toasts.some((item) => item.message === "Line added")).toBe(true),
  );
  expect(screen.getByText("Queen sheet · SHEET")).toBeInTheDocument();
  expect(screen.getByPlaceholderText("Quantity")).toHaveValue("1");
  expect(screen.getByPlaceholderText("Unit cost")).toHaveValue("0");
  await waitFor(() => expect(beforeUnload()).toBe(0));
  addSpy.mockRestore();
  removeSpy.mockRestore();
});

test("gates final job actions by the job status", async () => {
  vi.mocked(listLaundryJobs).mockResolvedValueOnce([
    { id: "job-done", job_number: "LJ-DONE", status: "completed", service_mode: "internal", total_cost: "10.0000" },
  ]);
  renderWithQuery(<Laundry token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));

  expect(screen.getByRole("button", { name: "Dispatch" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Receive" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Complete" })).toBeDisabled();
});

test("only enables receiving for a dispatched job", async () => {
  vi.mocked(listLaundryJobs).mockResolvedValueOnce([
    { id: "job-disp", job_number: "LJ-DISP", status: "dispatched", service_mode: "internal", total_cost: "10.0000" },
  ]);
  renderWithQuery(<Laundry token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));

  expect(screen.getByRole("button", { name: "Dispatch" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Receive" })).toBeEnabled();
  expect(screen.getByRole("button", { name: "Complete" })).toBeDisabled();
});
