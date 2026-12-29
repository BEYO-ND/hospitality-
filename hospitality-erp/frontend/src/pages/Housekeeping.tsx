import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  assignHousekeepingTask,
  completeHousekeepingTask,
  createHousekeepingTask,
  getRoomStatus,
  listAccommodationUnits,
  listEmployees,
  listHousekeepingTaskTypes,
  listHousekeepingTasks,
  listMaintenanceRequests,
  listWorkOrders,
  createMaintenanceRequest,
  createWorkOrder,
  addWorkOrderLine,
  completeWorkOrder,
  listProperties,
  recordRoomInspection,
} from "../api";
import { EntitySelect } from "../components/ui/entity-select";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { Checkbox } from "../components/ui/checkbox";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney, humanizeCode } from "../lib/format";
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
  const [maintenance, setMaintenance] = useState({
    propertyId: "",
    unitId: "",
    title: "",
    description: "",
    priority: "normal",
  });
  const [workOrder, setWorkOrder] = useState({
    propertyId: "",
    requestId: "",
    unitId: "",
    priority: "normal",
    description: "",
    quantity: "1",
    unitCost: "",
  });
  const [selectedWorkOrderId, setSelectedWorkOrderId] = useState("");

  useUnsavedChanges(
    taskForm.property_id !== "" ||
      taskForm.accommodation_unit_id !== "" ||
      taskForm.task_type_id !== "" ||
      employeeId !== "",
  );

  const tasks = useQuery({ queryKey: ["housekeeping-tasks"], queryFn: () => listHousekeepingTasks(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const units = useQuery({ queryKey: ["accommodation-units"], queryFn: () => listAccommodationUnits(token) });
  const taskTypes = useQuery({
    queryKey: ["housekeeping-task-types"],
    queryFn: () => listHousekeepingTaskTypes(token),
  });
  const employees = useQuery({ queryKey: ["employees"], queryFn: () => listEmployees(token) });
  const maintenanceRequests = useQuery({
    queryKey: ["maintenance-requests"],
    queryFn: () => listMaintenanceRequests(token),
  });
  const workOrders = useQuery({ queryKey: ["work-orders"], queryFn: () => listWorkOrders(token) });

  const unitLabel = (id: string | null | undefined) => {
    if (!id) return "—";
    if (units.isLoading || units.error) return units.isLoading ? "…" : "—";
    const row = (units.data ?? []).find((u) => u.id === id);
    return row ? row.name || row.code : "—";
  };
  const employeeLabel = (id: string | null | undefined) => {
    if (!id) return t("housekeeping.unassigned");
    if (employees.isLoading || employees.error) return employees.isLoading ? "…" : "—";
    const row = (employees.data ?? []).find((e) => e.id === id);
    return row ? row.display_name || row.employee_number : "—";
  };
  const unitOptions = (units.data ?? [])
    .filter((u) => !taskForm.property_id || u.property_id === taskForm.property_id)
    .map((u) => ({ value: u.id, label: u.name || u.code, description: u.code }));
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
  const createMaintenance = useMutation({
    mutationFn: () =>
      createMaintenanceRequest(token, {
        property_id: maintenance.propertyId,
        title: maintenance.title,
        description: maintenance.description || undefined,
        accommodation_unit_id: maintenance.unitId || undefined,
        priority: maintenance.priority,
      }),
    onSuccess: () => {
      setMaintenance({ propertyId: "", unitId: "", title: "", description: "", priority: "normal" });
      void queryClient.invalidateQueries({ queryKey: ["maintenance-requests"] });
    },
  });

  const createOrder = useMutation({
    mutationFn: () =>
      createWorkOrder(token, {
        property_id: workOrder.propertyId,
        work_order_type: "corrective",
        maintenance_request_id: workOrder.requestId || undefined,
        accommodation_unit_id: workOrder.unitId || undefined,
        priority: workOrder.priority,
      }),
    onSuccess: (row) => {
      setSelectedWorkOrderId(row.id);
      void queryClient.invalidateQueries({ queryKey: ["work-orders"] });
    },
  });

  const addLine = useMutation({
    mutationFn: () =>
      addWorkOrderLine(token, selectedWorkOrderId, {
        description: workOrder.description,
        quantity: workOrder.quantity,
        unit_cost: workOrder.unitCost || undefined,
      }),
    onSuccess: () => {
      setWorkOrder((value) => ({ ...value, description: "", unitCost: "" }));
      void queryClient.invalidateQueries({ queryKey: ["work-orders"] });
    },
  });

  const completeOrder = useMutation({
    mutationFn: () => completeWorkOrder(token, selectedWorkOrderId),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["work-orders"] }),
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

  const referenceErrors = [
    { query: properties, label: t("common.property") },
    { query: units, label: t("housekeeping.room") },
    { query: taskTypes, label: t("housekeeping.taskType") },
    { query: employees, label: t("housekeeping.assigneeColumn") },
    { query: maintenanceRequests, label: t("housekeeping.maintenanceRequest") },
  ].filter((item) => item.query.error);

  return (
    <div className="grid gap-6">
      <PageHeader title={t("housekeeping.title")} subtitle={t("housekeeping.subtitle")} />
      {referenceErrors.length > 0 && (
        <div className="grid gap-2">
          {referenceErrors.map(({ query, label }) => (
            <div key={label} className="grid gap-1">
              <span className="text-xs font-medium text-muted">{label}</span>
              <InlineError error={query.error} onRetry={() => void query.refetch()} />
            </div>
          ))}
        </div>
      )}

      <Section title={t("housekeeping.roomLookup")}>
        <div className="flex flex-wrap items-end gap-2">
          <EntitySelect
            label={t("housekeeping.unitForStatus")}
            options={(units.data ?? []).map((u) => ({
              value: u.id,
              label: u.name || u.code,
              description: u.code,
            }))}
            value={unitId}
            onChange={(id) => {
              setUnitId(id);
              setLookedUpUnit(id);
            }}
            disabled={units.isLoading}
            emptyMessage="No rooms/units found."
            emptyAction={!units.error ? <a href="#properties" className="font-medium text-brand-strong underline">Set up rooms</a> : undefined}
          />
          <Button variant="secondary" onClick={() => setLookedUpUnit(unitId)} disabled={!unitId}>
            {t("housekeeping.lookUp")}
          </Button>
          {roomStatus.data && (
            <span className="flex items-center gap-2 text-sm">
              <span className="font-medium text-ink">{(units.data ?? []).find((u) => u.id === lookedUpUnit)?.name || (units.data ?? []).find((u) => u.id === lookedUpUnit)?.code || ""}</span>
              {t("housekeeping.statusLabel")} <StatusBadge status={roomStatus.data.status_code} />
            </span>
          )}
          {roomStatus.error && <InlineError error={roomStatus.error} onRetry={() => void roomStatus.refetch()} />}
        </div>
      </Section>

      <Section
        title={t("housekeeping.tasks")}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs text-muted">{(tasks.data ?? []).length} task{(tasks.data ?? []).length === 1 ? "" : "s"}</span>
            <span className="text-xs text-muted">· {(units.data ?? []).filter((u) => u.status === "dirty").length} dirty rooms</span>
            <div role="group" aria-label="Task view" className="flex gap-1">
              <Button
                variant={taskView === "table" ? "default" : "secondary"}
                className="min-h-11 px-3 text-xs sm:min-h-10"
                onClick={() => setTaskView("table")}
              >
                {t("housekeeping.viewTable")}
              </Button>
              <Button
                variant={taskView === "board" ? "default" : "secondary"}
                className="min-h-11 px-3 text-xs sm:min-h-10"
                onClick={() => setTaskView("board")}
              >
                {t("housekeeping.viewBoard")}
              </Button>
            </div>
          </div>
        }
      >
        <StatusLegend statuses={["pending", "assigned", "in_progress", "completed"]} className="mb-3" />
        {tasks.error ? (
          <ErrorState
            message={tasks.error.message}
            onRetry={() => void tasks.refetch()}
          />
        ) : taskView === "board" ? (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            {BOARD_COLUMNS.map((column) => {
              const columnTasks = (tasks.data ?? []).filter((task) => task.status === column.status);
              return (
                <div key={column.status} className="rounded-card border border-line bg-canvas/40 p-2.5">
                  <p className="mb-2 flex items-center gap-2 px-1 text-xs font-semibold uppercase tracking-[0.1em] text-muted">
                    <span className={cn("h-1.5 w-1.5 rounded-full", column.dot)} aria-hidden="true" />
                    {column.label}
                    <span className="ml-auto rounded-full bg-surface px-1.5 py-0.5 text-xs tabular-nums text-muted ring-1 ring-inset ring-line">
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
                            "w-full rounded-control border bg-surface p-2.5 text-left shadow-card transition-all duration-200 hover:-translate-y-0.5 hover:shadow-card focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
                            selected === task.id ? "border-brand/60 ring-1 ring-brand/30" : "border-line",
                          )}
                        >
                          <span className="flex items-center justify-between gap-2">
                            <span className="truncate font-mono text-xs font-medium text-ink">{task.task_number}</span>
                            <StatusBadge status={task.status} />
                          </span>
                          <span className="mt-1 block truncate text-xs text-muted">
                            {unitLabel(task.accommodation_unit_id)}
                          </span>
                          <span className="mt-0.5 block truncate text-xs text-muted">
                            {employeeLabel(task.assigned_to_employee_id)}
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
                header: t("housekeeping.room"),
                render: (row) => <span className="text-xs">{unitLabel(row.accommodation_unit_id)}</span>,
              },
              {
                key: "assigned_to_employee_id",
                header: t("housekeeping.assigneeColumn"),
                render: (row) => <span className="text-xs">{employeeLabel(row.assigned_to_employee_id)}</span>,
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
          <EntitySelect
            label={t("common.property")}
            options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
            value={taskForm.property_id}
            onChange={(property_id) => setTaskForm({ property_id, accommodation_unit_id: "", task_type_id: "" })}
            disabled={properties.isLoading}
            emptyMessage="No properties found."
            emptyAction={!properties.error ? <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a> : undefined}
          />
          <EntitySelect
            label={t("housekeeping.room")}
            options={unitOptions}
            value={taskForm.accommodation_unit_id}
            onChange={(accommodation_unit_id) => setTaskForm({ ...taskForm, accommodation_unit_id })}
            disabled={units.isLoading || !taskForm.property_id}
            emptyMessage={taskForm.property_id ? "No rooms found for this property." : "Select a property first."}
            emptyAction={taskForm.property_id && !units.error ? <a href="#properties" className="font-medium text-brand-strong underline">Set up rooms</a> : undefined}
          />
          <EntitySelect
            label={t("housekeeping.taskType")}
            options={(taskTypes.data ?? []).map((tt) => ({ value: tt.id, label: tt.name, description: tt.code }))}
            value={taskForm.task_type_id}
            onChange={(task_type_id) => setTaskForm({ ...taskForm, task_type_id })}
            disabled={taskTypes.isLoading}
            emptyMessage="No housekeeping task types found."
          />
          <Button
            className="w-40"
            disabled={
              create.isPending || !taskForm.property_id || !taskForm.accommodation_unit_id || !taskForm.task_type_id
            }
            onClick={() => create.mutate()}
          >
            {t("housekeeping.createTask")}
          </Button>
          {create.error && <InlineError error={create.error} />}
        </div>
      </Section>

      <Section title={t("housekeeping.maintenance")}>
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="grid max-w-xl gap-3">
            <h3 className="text-sm font-semibold text-ink">{t("housekeeping.maintenanceRequest")}</h3>
            <EntitySelect
              label={t("common.property")}
              options={(properties.data ?? []).map((property) => ({
                value: property.id,
                label: property.name,
                description: property.code,
              }))}
              value={maintenance.propertyId}
              onChange={(propertyId) => setMaintenance((value) => ({ ...value, propertyId, unitId: "" }))}
              disabled={properties.isLoading}
              emptyMessage="No properties found."
              emptyAction={!properties.error ? <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a> : undefined}
            />
            <EntitySelect
              label={t("housekeeping.room")}
              options={(units.data ?? [])
                .filter((unit) => !maintenance.propertyId || unit.property_id === maintenance.propertyId)
                .map((unit) => ({ value: unit.id, label: unit.name || unit.code, description: unit.code }))}
              value={maintenance.unitId}
              onChange={(unitId) => setMaintenance((value) => ({ ...value, unitId }))}
              disabled={units.isLoading || !maintenance.propertyId}
              emptyMessage={maintenance.propertyId ? "No rooms found for this property." : "Select a property first."}
              emptyAction={maintenance.propertyId && !units.error ? <a href="#properties" className="font-medium text-brand-strong underline">Set up rooms</a> : undefined}
            />
            <Field label={t("housekeeping.requestTitle")}>
              <Input
                placeholder={t("housekeeping.requestTitle")}
                value={maintenance.title}
                onChange={(event) => setMaintenance((value) => ({ ...value, title: event.target.value }))}
              />
            </Field>
            <Field label={t("housekeeping.requestDescription")}>
              <Input
                placeholder={t("housekeeping.requestDescription")}
                value={maintenance.description}
                onChange={(event) => setMaintenance((value) => ({ ...value, description: event.target.value }))}
              />
            </Field>
            <Field label={t("housekeeping.priority")}>
              <Select
                value={maintenance.priority}
                onChange={(event) => setMaintenance((value) => ({ ...value, priority: event.target.value }))}
              >
                {["low", "normal", "high", "urgent"].map((priority) => (
                  <option key={priority} value={priority}>
                    {humanizeCode(priority)}
                  </option>
                ))}
              </Select>
            </Field>
            <Button
              disabled={createMaintenance.isPending || !maintenance.propertyId || !maintenance.title}
              onClick={() => createMaintenance.mutate()}
            >
              {t("housekeeping.createRequest")}
            </Button>
            {createMaintenance.error && <InlineError error={createMaintenance.error} />}
          </div>

          <div className="grid max-w-xl gap-3">
            <h3 className="text-sm font-semibold text-ink">{t("housekeeping.workOrders")}</h3>
            <EntitySelect
              label={t("common.property")}
              options={(properties.data ?? []).map((property) => ({
                value: property.id,
                label: property.name,
                description: property.code,
              }))}
              value={workOrder.propertyId}
              onChange={(propertyId) => setWorkOrder((value) => ({ ...value, propertyId, requestId: "", unitId: "" }))}
              disabled={properties.isLoading}
              emptyMessage="No properties found."
              emptyAction={!properties.error ? <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a> : undefined}
            />
            <EntitySelect
              label={t("housekeeping.maintenanceRequest")}
              options={(maintenanceRequests.data ?? []).map((request) => ({
                value: request.id,
                label: request.title,
                description: `${request.request_number} · ${request.status}`,
              }))}
              value={workOrder.requestId}
              onChange={(requestId) => setWorkOrder((value) => ({ ...value, requestId }))}
              disabled={maintenanceRequests.isLoading}
              emptyMessage="No maintenance requests found."
            />
            <Button
              variant="secondary"
              disabled={createOrder.isPending || !workOrder.propertyId}
              onClick={() => createOrder.mutate()}
            >
              {t("housekeeping.createWorkOrder")}
            </Button>
            {createOrder.error && <InlineError error={createOrder.error} />}

            {selectedWorkOrderId && (
              <div className="grid gap-3 rounded-card border border-line p-3">
                <h4 className="text-sm font-semibold text-ink">{t("housekeeping.workOrderLine")}</h4>
                <Field label={t("housekeeping.lineDescription")}>
                  <Input
                    placeholder={t("housekeeping.lineDescription")}
                    value={workOrder.description}
                    onChange={(event) => setWorkOrder((value) => ({ ...value, description: event.target.value }))}
                  />
                </Field>
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field label={t("housekeeping.quantity")}>
                    <Input
                      inputMode="decimal"
                      placeholder={t("housekeeping.quantity")}
                      value={workOrder.quantity}
                      onChange={(event) => setWorkOrder((value) => ({ ...value, quantity: event.target.value }))}
                    />
                  </Field>
                  <Field label={t("housekeeping.unitCost")}>
                    <Input
                      inputMode="decimal"
                      placeholder={t("housekeeping.unitCost")}
                      value={workOrder.unitCost}
                      onChange={(event) => setWorkOrder((value) => ({ ...value, unitCost: event.target.value }))}
                    />
                  </Field>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    variant="secondary"
                    disabled={addLine.isPending || !workOrder.description}
                    onClick={() => addLine.mutate()}
                  >
                    {t("housekeeping.addLine")}
                  </Button>
                  <Button variant="secondary" disabled={completeOrder.isPending} onClick={() => completeOrder.mutate()}>
                    {t("housekeeping.completeWorkOrder")}
                  </Button>
                </div>
                {addLine.error && <InlineError error={addLine.error} />}
                {completeOrder.error && <InlineError error={completeOrder.error} />}
              </div>
            )}
          </div>
        </div>

        <div className="mt-4">
          {workOrders.error ? (
            <ErrorState message={workOrders.error.message} onRetry={() => void workOrders.refetch()} />
          ) : (
            <DataTable
              storageKey="housekeeping-work-orders"
              caption={t("housekeeping.workOrders")}
              columns={[
                {
                  key: "work_order_number",
                  header: "Work order",
                  render: (row) => <span className="font-mono">{row.work_order_number}</span>,
                },
                { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
                { key: "total_cost", header: t("common.total"), render: (row) => formatMoney(row.total_cost) },
                {
                  key: "select",
                  header: t("common.select"),
                  render: (row) => (
                    <Button variant="ghost" onClick={() => setSelectedWorkOrderId(row.id)}>
                      {selectedWorkOrderId === row.id ? t("common.selected") : t("common.select")}
                    </Button>
                  ),
                },
              ]}
              rows={workOrders.data ?? []}
              rowKey={(row) => row.id}
              loading={workOrders.isLoading}
              searchable
              emptyTitle={t("housekeeping.workOrders")}
              emptyDescription="No work orders yet."
            />
          )}
        </div>
      </Section>

      {selected && (
        <Section title={t("housekeeping.selectedActions")}>
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap items-end gap-2">
              <EntitySelect
                label={t("housekeeping.assigneeColumn")}
                options={(employees.data ?? [])
                  .filter((e) => e.status === "active")
                  .map((e) => ({
                    value: e.id,
                    label: e.display_name || e.employee_number,
                    description: e.employee_number,
                  }))}
                value={employeeId}
                onChange={setEmployeeId}
                disabled={employees.isLoading}
              />
              <Button variant="secondary" onClick={() => assign.mutate()} disabled={assign.isPending || !employeeId}>
                {t("housekeeping.assign")}
              </Button>
            </div>
            {assign.error && <InlineError error={assign.error} />}
            <label className="flex items-center gap-2 text-sm font-medium">
              <Checkbox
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
            {complete.error && <InlineError error={complete.error} />}

            <h3 className="mt-2 text-sm font-semibold text-ink">{t("housekeeping.inspection")}</h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Field label="Inspection result">
                <Select
                  value={inspection.result}
                  onChange={(e) => setInspection({ ...inspection, result: e.target.value })}
                >
                  {["pass", "fail", "conditional"].map((result) => (
                    <option key={result} value={result}>
                      {humanizeCode(result)}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label={t("housekeeping.itemName")}>
                <Input
                  placeholder={t("housekeeping.itemName")}
                  value={inspection.itemName}
                  onChange={(e) => setInspection({ ...inspection, itemName: e.target.value })}
                />
              </Field>
              <Field label="Item result">
                <Select
                  value={inspection.itemResult}
                  onChange={(e) => setInspection({ ...inspection, itemResult: e.target.value })}
                >
                  {["pass", "fail", "not_applicable"].map((result) => (
                    <option key={result} value={result}>
                      {humanizeCode(result)}
                    </option>
                  ))}
                </Select>
              </Field>
              <div className="flex items-end">
                <Button variant="secondary" onClick={() => inspect.mutate()} disabled={inspect.isPending}>
                  {t("housekeeping.recordInspection")}
                </Button>
              </div>
            </div>
            {inspect.error && <InlineError error={inspect.error} />}
          </div>
        </Section>
      )}
    </div>
  );
}
