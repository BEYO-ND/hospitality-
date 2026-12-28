import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import {
  completeHousekeepingTask,
  createHousekeepingTask,
  getRoomStatus,
  listHousekeepingTasks,
  listWorkOrders,
  recordRoomInspection,
} from "../api";
import { Housekeeping } from "./Housekeeping";

vi.mock("../api", () => ({
  listHousekeepingTasks: vi.fn().mockResolvedValue([
    {
      id: "task-1",
      task_number: "HK-1",
      status: "assigned",
      accommodation_unit_id: "unit-1",
      assigned_to_employee_id: "emp-1",
    },
  ]),
  listProperties: vi.fn().mockResolvedValue([{ id: "prop-1", code: "P1", name: "Grand Horizon" }]),
  listAccommodationUnits: vi
    .fn()
    .mockResolvedValue([{ id: "unit-1", property_id: "prop-1", code: "101", name: "Room 101", status: "active" }]),
  listHousekeepingTaskTypes: vi
    .fn()
    .mockResolvedValue([{ id: "type-1", code: "CHKOUT", name: "Checkout clean", status: "active" }]),
  listEmployees: vi
    .fn()
    .mockResolvedValue([
      { id: "emp-1", employee_number: "E-1", display_name: "Maria House", status: "active", property_id: "prop-1" },
    ]),
  getRoomStatus: vi.fn().mockResolvedValue({ accommodation_unit_id: "unit-1", status_code: "dirty" }),
  createHousekeepingTask: vi.fn().mockResolvedValue({ id: "task-2", task_number: "HK-2", status: "pending" }),
  assignHousekeepingTask: vi.fn().mockResolvedValue({ id: "task-1", status: "assigned" }),
  completeHousekeepingTask: vi.fn().mockResolvedValue({ id: "task-1", status: "completed" }),
  recordRoomInspection: vi.fn().mockResolvedValue({ id: "ins-1", inspection_number: "INS-1", result: "pass" }),
  listMaintenanceRequests: vi.fn().mockResolvedValue([]),
  listWorkOrders: vi.fn().mockResolvedValue([]),
  createMaintenanceRequest: vi.fn().mockResolvedValue({ id: "request-1", request_number: "MR-1", status: "open" }),
  createWorkOrder: vi.fn().mockResolvedValue({ id: "order-1", work_order_number: "WO-1", status: "open" }),
  addWorkOrderLine: vi.fn().mockResolvedValue({ id: "line-1", line_no: 1, line_cost: "1.0000" }),
  completeWorkOrder: vi.fn().mockResolvedValue({ id: "order-1", status: "completed", total_cost: "1.0000" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists tasks with human-readable names and looks up the room status", async () => {
  renderWithQuery(<Housekeeping token="t" />);
  expect(await screen.findByText("HK-1")).toBeInTheDocument();
  expect(screen.getAllByText("Room 101").length).toBeGreaterThan(0);
  expect(screen.getAllByText("Maria House").length).toBeGreaterThan(0);

  fireEvent.change(screen.getByRole("combobox", { name: "Unit ID for room status" }), {
    target: { value: "unit-1" },
  });
  await waitFor(() => expect(vi.mocked(getRoomStatus)).toHaveBeenCalledWith("t", "unit-1"));
  expect((await screen.findAllByText("dirty")).length).toBeGreaterThan(0);
});

test("creates a task using searchable dropdowns with readable options", async () => {
  renderWithQuery(<Housekeeping token="t" />);
  await screen.findByText("HK-1");

  expect(screen.getAllByRole("option", { name: "Grand Horizon — P1" }).length).toBeGreaterThan(0);
  fireEvent.change(screen.getAllByRole("combobox", { name: "Property" })[0], { target: { value: "prop-1" } });
  fireEvent.change(screen.getAllByRole("combobox", { name: "Room" })[0], { target: { value: "unit-1" } });
  fireEvent.change(screen.getByRole("combobox", { name: "Task type" }), { target: { value: "type-1" } });
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));

  await waitFor(() =>
    expect(vi.mocked(createHousekeepingTask)).toHaveBeenCalledWith("t", {
      property_id: "prop-1",
      accommodation_unit_id: "unit-1",
      task_type_id: "type-1",
    }),
  );
});

test("completes the selected task and records an inspection", async () => {
  renderWithQuery(<Housekeeping token="t" />);
  fireEvent.click(await screen.findByRole("button", { name: /^select$/i }));
  fireEvent.click(screen.getByRole("button", { name: /^complete$/i }));
  await waitFor(() => expect(vi.mocked(completeHousekeepingTask)).toHaveBeenCalledWith("t", "task-1", false));

  fireEvent.click(screen.getByRole("button", { name: /record inspection/i }));
  await waitFor(() =>
    expect(vi.mocked(recordRoomInspection)).toHaveBeenCalledWith(
      "t",
      expect.objectContaining({ task_id: "task-1", result: "pass" }),
    ),
  );
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Housekeeping token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});

test("switches to the board view and selects a task card", async () => {
  renderWithQuery(<Housekeeping token="t" />);
  await screen.findByText("HK-1");
  fireEvent.click(screen.getByRole("button", { name: "Board" }));
  const card = screen.getByRole("button", { name: /HK-1/ });
  fireEvent.click(card);
  expect(screen.getByText("Selected task actions")).toBeInTheDocument();
});

test("shows a task query error with retry instead of an empty board", async () => {
  vi.mocked(listHousekeepingTasks).mockRejectedValueOnce(new Error("Tasks unavailable"));
  renderWithQuery(<Housekeeping token="t" />);

  expect(await screen.findByText("Tasks unavailable")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  expect(screen.queryByText("No cleaning tasks yet")).not.toBeInTheDocument();
});

test("always renders the work orders table with formatted costs", async () => {
  vi.mocked(listWorkOrders).mockResolvedValueOnce([
    { id: "wo-1", work_order_number: "WO-1", status: "open", total_cost: "12.50" },
  ]);
  renderWithQuery(<Housekeeping token="t" />);

  expect(await screen.findByText("WO-1")).toBeInTheDocument();
  const table = within(screen.getByRole("table", { name: "Work orders" }));
  expect(table.getByText(/12\.50/)).toBeInTheDocument();
  expect(table.getByRole("columnheader", { name: "Status" })).toBeInTheDocument();
});
