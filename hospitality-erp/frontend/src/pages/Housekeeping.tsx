import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  assignHousekeepingTask,
  completeHousekeepingTask,
  createHousekeepingTask,
  getRoomStatus,
  listHousekeepingTasks,
  recordRoomInspection,
} from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";

interface Props {
  token: string;
}

const emptyTask = { property_id: "", accommodation_unit_id: "", task_type_id: "" };

export function Housekeeping({ token }: Props) {
  const queryClient = useQueryClient();
  const [unitId, setUnitId] = useState("");
  const [lookedUpUnit, setLookedUpUnit] = useState("");
  const [taskForm, setTaskForm] = useState(emptyTask);
  const [selected, setSelected] = useState<string | null>(null);
  const [employeeId, setEmployeeId] = useState("");
  const [inspectionRequired, setInspectionRequired] = useState(false);
  const [inspection, setInspection] = useState({ result: "pass", itemName: "Bathroom", itemResult: "pass" });

  const tasks = useQuery({ queryKey: ["housekeeping-tasks"], queryFn: () => listHousekeepingTasks(token) });
  const roomStatus = useQuery({
    queryKey: ["room-status", lookedUpUnit],
    queryFn: () => getRoomStatus(token, lookedUpUnit),
    enabled: lookedUpUnit !== "",
  });
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["housekeeping-tasks"] });
    void queryClient.invalidateQueries({ queryKey: ["room-status"] });
  };

  const create = useMutation({
    mutationFn: () => createHousekeepingTask(token, taskForm),
    onSuccess: (row) => {
      setSelected(row.id);
      setTaskForm(emptyTask);
      invalidate();
    },
  });
  const assign = useMutation({
    mutationFn: () => assignHousekeepingTask(token, selected!, employeeId),
    onSuccess: invalidate,
  });
  const complete = useMutation({
    mutationFn: () => completeHousekeepingTask(token, selected!, inspectionRequired),
    onSuccess: invalidate,
  });
  const inspect = useMutation({
    mutationFn: () =>
      recordRoomInspection(token, {
        task_id: selected!,
        result: inspection.result,
        items: [{ item_name: inspection.itemName, result: inspection.itemResult }],
      }),
    onSuccess: invalidate,
  });

  const error = create.error ?? assign.error ?? complete.error ?? inspect.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Housekeeping</h2>
      {error && <p className="text-sm text-danger">{error.message}</p>}

      <div className="flex flex-wrap items-end gap-2">
        <Input placeholder="Unit ID for room status" value={unitId} onChange={(e) => setUnitId(e.target.value)} />
        <Button variant="secondary" onClick={() => setLookedUpUnit(unitId)}>
          Look up
        </Button>
        {roomStatus.data && (
          <span className="text-sm">
            Status: <strong>{roomStatus.data.status_code}</strong>
          </span>
        )}
        {roomStatus.error && <span className="text-sm text-danger">{roomStatus.error.message}</span>}
      </div>

      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-line text-left text-muted">
            <th className="py-2 pr-3">Task</th>
            <th className="py-2 pr-3">Status</th>
            <th className="py-2 pr-3">Unit</th>
            <th className="py-2 pr-3">Assignee</th>
            <th className="py-2">Select</th>
          </tr>
        </thead>
        <tbody>
          {(tasks.data ?? []).map((row) => (
            <tr key={row.id} className={`border-b border-line/60 ${selected === row.id ? "bg-brand-soft/60" : ""}`}>
              <td className="py-2 pr-3 font-mono">{row.task_number}</td>
              <td className="py-2 pr-3">
                <StatusBadge status={row.status} />
              </td>
              <td className="py-2 pr-3 font-mono text-xs">{row.accommodation_unit_id}</td>
              <td className="py-2 pr-3 font-mono text-xs">{row.assigned_to_employee_id ?? "—"}</td>
              <td className="py-2">
                <Button variant="ghost" onClick={() => setSelected(row.id)}>
                  {selected === row.id ? "Selected" : "Select"}
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New cleaning task</h3>
        <Input
          placeholder="Property ID"
          value={taskForm.property_id}
          onChange={(e) => setTaskForm({ ...taskForm, property_id: e.target.value })}
        />
        <Input
          placeholder="Unit ID"
          value={taskForm.accommodation_unit_id}
          onChange={(e) => setTaskForm({ ...taskForm, accommodation_unit_id: e.target.value })}
        />
        <Input
          placeholder="Task type ID"
          value={taskForm.task_type_id}
          onChange={(e) => setTaskForm({ ...taskForm, task_type_id: e.target.value })}
        />
        <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
          Create task
        </Button>
      </div>

      {selected && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">Selected task actions</h3>
          <div className="flex flex-wrap items-end gap-2">
            <Input placeholder="Employee ID" value={employeeId} onChange={(e) => setEmployeeId(e.target.value)} />
            <Button variant="secondary" onClick={() => assign.mutate()} disabled={assign.isPending}>
              Assign
            </Button>
          </div>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input
              type="checkbox"
              checked={inspectionRequired}
              onChange={(e) => setInspectionRequired(e.target.checked)}
            />
            Inspection required on completion
          </label>
          <Button variant="secondary" className="w-40" onClick={() => complete.mutate()} disabled={complete.isPending}>
            Complete
          </Button>

          <h3 className="text-base font-semibold">Inspection</h3>
          <div className="flex flex-wrap items-end gap-2">
            <select
              className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
              value={inspection.result}
              onChange={(e) => setInspection({ ...inspection, result: e.target.value })}
            >
              <option value="pass">pass</option>
              <option value="fail">fail</option>
              <option value="conditional">conditional</option>
            </select>
            <Input
              placeholder="Item name"
              value={inspection.itemName}
              onChange={(e) => setInspection({ ...inspection, itemName: e.target.value })}
            />
            <select
              className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
              value={inspection.itemResult}
              onChange={(e) => setInspection({ ...inspection, itemResult: e.target.value })}
            >
              <option value="pass">pass</option>
              <option value="fail">fail</option>
              <option value="not_applicable">not_applicable</option>
            </select>
            <Button variant="secondary" onClick={() => inspect.mutate()} disabled={inspect.isPending}>
              Record inspection
            </Button>
          </div>
        </div>
      )}
    </section>
  );
}
