import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { completeHousekeepingTask, getRoomStatus, recordRoomInspection } from "../api";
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
  getRoomStatus: vi.fn().mockResolvedValue({ accommodation_unit_id: "unit-1", status_code: "dirty" }),
  createHousekeepingTask: vi.fn().mockResolvedValue({ id: "task-2", task_number: "HK-2", status: "pending" }),
  assignHousekeepingTask: vi.fn().mockResolvedValue({ id: "task-1", status: "assigned" }),
  completeHousekeepingTask: vi.fn().mockResolvedValue({ id: "task-1", status: "completed" }),
  recordRoomInspection: vi.fn().mockResolvedValue({ id: "ins-1", inspection_number: "INS-1", result: "pass" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists tasks and looks up the room status", async () => {
  renderWithQuery(<Housekeeping token="t" />);
  expect(await screen.findByText("HK-1")).toBeInTheDocument();

  fireEvent.change(screen.getByPlaceholderText("Unit ID for room status"), { target: { value: "unit-1" } });
  fireEvent.click(screen.getByRole("button", { name: /look up/i }));
  await waitFor(() => expect(vi.mocked(getRoomStatus)).toHaveBeenCalledWith("t", "unit-1"));
  expect(await screen.findByText("dirty")).toBeInTheDocument();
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
