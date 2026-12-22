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
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";
import { cn } from "../lib/utils";

interface Props {
  token: string;
}

const emptyTask = { property_id: "", accommodation_unit_id: "", task_type_id: "" };

/** Task statuses from the backend enum (operations.housekeeping_task). */
const BOARD_COLUMNS = [
  { status: "pending", label: "Pending", dot: "bg-muted" },
  { status: "assigned", label: "Assigned", dot: "bg-accent" },
  { status: "in_progress", label: "In progress", dot: "bg-brand" },
  { status: "completed", label: "Completed", dot: "bg-brand-strong" },
] as const;

export function Housekeeping({ token }: Props) {
  const queryClient = useQueryClient();
  const [unitId, setUnitId] = useState("");
  const [lookedUpUnit, setLookedUpUnit] = useState("");
  const [taskForm, setTaskForm] = useState(emptyTask);
  const [selected, setSelected] = useState<string | null>(null);
  const [employeeId, setEmployeeId] = useState("");
  const [inspectionRequired, setInspectionRequired] = useState(false);
  const [inspection, setInspection] = useState({ result: "pass", itemName: "Bathroom", itemResult: "pass" });
  const [taskView, setTaskView] = useState<"table" | "board">("table");

  useUnsavedChanges(
    taskForm.property_id !== "" ||
      taskForm.accommodation_unit_id !== "" ||
      taskForm.task_type_id !== "" ||
      employeeId !== "",
  );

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
    <div className="grid gap-6">
      <PageHeader title={t("housekeeping.title")} subtitle={t("housekeeping.subtitle")} />
      {error && <InlineError error={error} />}

      <Section title={t("housekeeping.roomLookup")}>
        <div className="flex flex-wrap items-end gap-2">
          <Input
            placeholder={t("housekeeping.unitForStatus")}
            value={unitId}
            onChange={(e) => setUnitId(e.target.value)}
          />
          <Button variant="secondary" onClick={() => setLookedUpUnit(unitId)}>
            {t("housekeeping.lookUp")}
          </Button>
          {roomStatus.data && (
            <span className="text-sm">
              {t("housekeeping.statusLabel")} <strong>{roomStatus.data.status_code}</strong>
            </span>
          )}
          {roomStatus.error && <InlineError error={roomStatus.error} onRetry={() => void roomStatus.refetch()} />}
        </div>
      </Section>

      <Section
        title={t("housekeeping.tasks")}
        actions={
          <div role="group" aria-label="Task view" className="flex gap-1">
            <Button
              variant={taskView === "table" ? "default" : "secondary"}
              className="min-h-11 px-3 text-xs sm:min-h-8"
              onClick={() => setTaskView("table")}
            >
              {t("housekeeping.viewTable")}
            </Button>
            <Button
              variant={taskView === "board" ? "default" : "secondary"}
              className="min-h-11 px-3 text-xs sm:min-h-8"
              onClick={() => setTaskView("board")}
            >
              {t("housekeeping.viewBoard")}
            </Button>
          </div>
        }
      >
        {taskView === "board" ? (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            {BOARD_COLUMNS.map((column) => {
              const columnTasks = (tasks.data ?? []).filter((task) => task.status === column.status);
              return (
                <div key={column.status} className="rounded-card border border-line bg-canvas/40 p-2.5">
                  <p className="mb-2 flex items-center gap-2 px-1 text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">
                    <span className={cn("h-1.5 w-1.5 rounded-full", column.dot)} aria-hidden="true" />
                    {column.label}
                    <span className="ml-auto rounded-full bg-surface px-1.5 py-0.5 text-[10px] tabular-nums text-muted ring-1 ring-inset ring-line">
                      {columnTasks.length}
                    </span>
                  </p>
                  <ul className="grid gap-2">
                    {columnTasks.length === 0 && (
                      <li className="rounded-control border border-dashed border-line px-2 py-5 text-center text-xs text-muted">
                        {t("housekeeping.noTasks")}
                      </li>
                    )}
                    {columnTasks.map((task) => (
                      <li key={task.id}>
                        <button
                          type="button"
                          onClick={() => setSelected(task.id)}
                          className={cn(
                            "w-full rounded-control border bg-surface p-2.5 text-left shadow-[0_1px_2px_rgba(38,53,45,0.05)] transition-all duration-200 hover:-translate-y-0.5 hover:shadow-card",
                            selected === task.id ? "border-brand/60 ring-1 ring-brand/30" : "border-line",
                          )}
                        >
                          <span className="flex items-center justify-between gap-2">
                            <span className="truncate font-mono text-xs font-medium text-ink">{task.task_number}</span>
                            <StatusBadge status={task.status} />
                          </span>
                          <span className="mt-1 block truncate text-xs text-muted">
                            {t("housekeeping.unit", { id: task.accommodation_unit_id })}
                          </span>
                          <span className="mt-0.5 block truncate text-xs text-muted">
                            {task.assigned_to_employee_id
                              ? t("housekeeping.assignee", { id: task.assigned_to_employee_id })
                              : t("housekeeping.unassigned")}
                          </span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>
        ) : (
          <DataTable
            storageKey="housekeeping-tasks"
            caption={t("housekeeping.tasks")}
            columns={[
              {
                key: "task_number",
                header: t("housekeeping.task"),
                sortable: true,
                render: (row) => <span className="font-mono">{row.task_number}</span>,
              },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "accommodation_unit_id",
                header: "Unit",
                render: (row) => <span className="font-mono text-xs">{row.accommodation_unit_id}</span>,
              },
              {
                key: "assigned_to_employee_id",
                header: t("housekeeping.assigneeColumn"),
                render: (row) => <span className="font-mono text-xs">{row.assigned_to_employee_id ?? "—"}</span>,
              },
              {
                key: "select",
                header: t("common.select"),
                render: (row) => (
                  <Button variant="ghost" onClick={() => setSelected(row.id)}>
                    {selected === row.id ? t("common.selected") : t("common.select")}
                  </Button>
                ),
              },
            ]}
            rows={tasks.data ?? []}
            rowKey={(row) => row.id}
            loading={tasks.isLoading}
            searchable
            emptyTitle={t("housekeeping.emptyTitle")}
            emptyDescription={t("housekeeping.emptyDescription")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("new-task")}>
                {t("housekeeping.createTask")}
              </Button>
            }
          />
        )}
      </Section>

      <Section title={t("housekeeping.newTask")}>
        <div id="new-task" className="grid max-w-xl gap-3">
          <Input
            placeholder={t("common.propertyId")}
            value={taskForm.property_id}
            onChange={(e) => setTaskForm({ ...taskForm, property_id: e.target.value })}
          />
          <Input
            placeholder={t("housekeeping.unitId")}
            value={taskForm.accommodation_unit_id}
            onChange={(e) => setTaskForm({ ...taskForm, accommodation_unit_id: e.target.value })}
          />
          <Input
            placeholder={t("housekeeping.taskTypeId")}
            value={taskForm.task_type_id}
            onChange={(e) => setTaskForm({ ...taskForm, task_type_id: e.target.value })}
          />
          <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
            {t("housekeeping.createTask")}
          </Button>
        </div>
      </Section>

      {selected && (
        <Section title={t("housekeeping.selectedActions")}>
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap items-end gap-2">
              <Input
                placeholder={t("housekeeping.employeeId")}
                value={employeeId}
                onChange={(e) => setEmployeeId(e.target.value)}
              />
              <Button variant="secondary" onClick={() => assign.mutate()} disabled={assign.isPending}>
                {t("housekeeping.assign")}
              </Button>
            </div>
            <label className="flex items-center gap-2 text-sm font-medium">
              <input
                type="checkbox"
                className="accent-brand"
                checked={inspectionRequired}
                onChange={(e) => setInspectionRequired(e.target.checked)}
              />
              {t("housekeeping.inspectionRequired")}
            </label>
            <Button
              variant="secondary"
              className="w-40"
              onClick={() => complete.mutate()}
              disabled={complete.isPending}
            >
              {t("common.complete")}
            </Button>

            <h3 className="mt-2">{t("housekeeping.inspection")}</h3>
            <div className="flex flex-wrap items-end gap-2">
              <select
                aria-label="Inspection result"
                className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
                value={inspection.result}
                onChange={(e) => setInspection({ ...inspection, result: e.target.value })}
              >
                <option value="pass">pass</option>
                <option value="fail">fail</option>
                <option value="conditional">conditional</option>
              </select>
              <Input
                placeholder={t("housekeeping.itemName")}
                value={inspection.itemName}
                onChange={(e) => setInspection({ ...inspection, itemName: e.target.value })}
              />
              <select
                aria-label="Item result"
                className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
                value={inspection.itemResult}
                onChange={(e) => setInspection({ ...inspection, itemResult: e.target.value })}
              >
                <option value="pass">pass</option>
                <option value="fail">fail</option>
                <option value="not_applicable">not_applicable</option>
              </select>
              <Button variant="secondary" onClick={() => inspect.mutate()} disabled={inspect.isPending}>
                {t("housekeeping.recordInspection")}
              </Button>
            </div>
          </div>
        </Section>
      )}
    </div>
  );
}
