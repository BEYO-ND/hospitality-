import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  addLaundryLine,
  createLaundryJob,
  createLinenType,
  laundryAction,
  listInventoryItems,
  listLaundryJobs,
  listLaundryProviders,
  listLinenConditions,
  listLinenTypes,
  listProperties,
} from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { CopyText } from "../components/ui/copy-text";
import { EntitySelect } from "../components/ui/entity-select";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { Skeleton } from "../components/ui/skeleton";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney, humanizeCode } from "../lib/format";
import { t } from "../i18n/messages";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { scrollToSection } from "../lib/scroll-to-section";
import { toast } from "../components/ui/toast";

type LaundryJob = Awaited<ReturnType<typeof listLaundryJobs>>[number];
type LineForm = typeof emptyLine;

interface AddedLine {
  id: string;
  name: string;
  condition: string;
  quantity: string;
  unit_cost: string;
  total_cost: string;
}

interface Props {
  token: string;
}

const emptyJob = { property_id: "", service_mode: "internal", job_type: "wash", provider_id: "" };
const emptyLine = { linen_type_id: "", condition_code: "used", quantity: "1", unit_cost: "0" };
const emptyNewLinen = { code: "", name: "", size: "", inventory_item_id: "" };

/** Allowed source statuses from backend/app/services/laundry.py. */
const DISPATCH_STATUSES = new Set(["draft", "collected"]);

export function Laundry({ token }: Props) {
  const queryClient = useQueryClient();
  const [jobForm, setJobForm] = useState(emptyJob);
  const [lineForm, setLineForm] = useState<LineForm>(emptyLine);
  const [selected, setSelected] = useState<string | null>(null);
  const [newLinen, setNewLinen] = useState(emptyNewLinen);
  const [addedLines, setAddedLines] = useState<Record<string, AddedLine[]>>({});

  const jobs = useQuery({ queryKey: ["laundry-jobs"], queryFn: () => listLaundryJobs(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const providers = useQuery({ queryKey: ["laundry-providers"], queryFn: () => listLaundryProviders(token) });
  const linenTypes = useQuery({ queryKey: ["linen-types"], queryFn: () => listLinenTypes(token) });
  const conditions = useQuery({ queryKey: ["linen-conditions"], queryFn: () => listLinenConditions(token) });
  const inventoryItems = useQuery({ queryKey: ["inventory-items"], queryFn: () => listInventoryItems(token) });
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["laundry-jobs"] });

  useUnsavedChanges(
    !!jobForm.property_id ||
      !!jobForm.provider_id ||
      jobForm.service_mode !== emptyJob.service_mode ||
      jobForm.job_type !== emptyJob.job_type ||
      lineForm.linen_type_id !== emptyLine.linen_type_id ||
      lineForm.condition_code !== emptyLine.condition_code ||
      lineForm.quantity !== emptyLine.quantity ||
      lineForm.unit_cost !== emptyLine.unit_cost ||
      !!newLinen.code ||
      !!newLinen.name ||
      !!newLinen.size ||
      !!newLinen.inventory_item_id,
  );

  const create = useMutation({
    mutationFn: () =>
      createLaundryJob(token, {
        property_id: jobForm.property_id,
        service_mode: jobForm.service_mode,
        job_type: jobForm.job_type,
        provider_id: jobForm.service_mode === "outsourced" && jobForm.provider_id ? jobForm.provider_id : undefined,
      }),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["laundry-jobs"] });
      const previous = queryClient.getQueryData<LaundryJob[]>(["laundry-jobs"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<LaundryJob[]>(["laundry-jobs"], (rows = []) => [
        {
          id: tempId,
          job_number: "LJ-...",
          service_mode: jobForm.service_mode,
          status: "draft",
          total_cost: "0",
        } as LaundryJob,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: LaundryJob[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["laundry-jobs"], context.previous);
      }
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<LaundryJob[]>(["laundry-jobs"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? { ...item, ...row } : item)),
      );
      setSelected(row.id);
      setJobForm(emptyJob);
    },
    onSettled: invalidate,
  });
  const createLinen = useMutation({
    mutationFn: () =>
      createLinenType(token, {
        code: newLinen.code.trim(),
        name: newLinen.name.trim(),
        size: newLinen.size.trim() || undefined,
        inventory_item_id: newLinen.inventory_item_id,
      }),
    onSuccess: () => {
      setNewLinen(emptyNewLinen);
      void queryClient.invalidateQueries({ queryKey: ["linen-types"] });
    },
    onError: (error: Error) => {
      toast(error.message, "error");
    },
  });
  const addLine = useMutation({
    mutationFn: ({ jobId, form }: { jobId: string; form: LineForm }) => addLaundryLine(token, jobId, form),
    onSuccess: (row, variables) => {
      const linen = (linenTypes.data ?? []).find((lt) => lt.id === variables.form.linen_type_id);
      const condition = (conditions.data ?? []).find((c) => c.code === variables.form.condition_code);
      setAddedLines((current) => ({
        ...current,
        [variables.jobId]: [
          ...(current[variables.jobId] ?? []),
          {
            id: row.id,
            name: linen ? `${linen.name} · ${linen.code}` : t("laundry.linenType"),
            condition: condition?.name ?? humanizeCode(variables.form.condition_code),
            quantity: variables.form.quantity,
            unit_cost: variables.form.unit_cost,
            total_cost: row.total_cost,
          },
        ],
      }));
      setLineForm(emptyLine);
      toast("Line added", "success");
      invalidate();
    },
  });
  const action = useMutation({
    mutationFn: (name: "dispatch" | "receive" | "complete") => laundryAction(token, selected!, name),
    onSuccess: invalidate,
  });

  const selectedJob = (jobs.data ?? []).find((row) => row.id === selected);
  const referenceErrors = [
    { query: properties, label: t("common.property") },
    { query: providers, label: t("laundry.provider") },
    { query: inventoryItems, label: t("laundry.inventoryItem") },
  ].filter((item) => item.query.error);

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("laundry.title")}
        subtitle={t("laundry.subtitle")}
        actions={<Button onClick={() => scrollToSection("new-job")}>{t("laundry.createJob")}</Button>}
      />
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

      <Section title={t("laundry.jobs")}>
        <StatusLegend statuses={["draft", "collected", "dispatched", "received", "completed"]} className="mb-3" />
        {jobs.error ? (
          <ErrorState message={jobs.error.message} onRetry={() => void jobs.refetch()} />
        ) : (
          <DataTable
            storageKey="laundry-jobs"
            caption={t("laundry.jobs")}
            columns={[
              {
                key: "job_number",
                header: t("laundry.job"),
                sortable: true,
                render: (row) => <span className="font-mono">{row.job_number}</span>,
              },
              { key: "service_mode", header: t("laundry.mode"), sortable: true },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "total_cost",
                header: t("laundry.cost"),
                sortable: true,
                render: (row) => formatMoney(row.total_cost),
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
            rows={jobs.data ?? []}
            rowKey={(row) => row.id}
            loading={jobs.isLoading}
            searchable
            emptyTitle={t("laundry.emptyTitle")}
            emptyDescription={t("laundry.emptyDescription")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("new-job")}>
                {t("laundry.createJob")}
              </Button>
            }
          />
        )}
      </Section>

      <Section title={t("laundry.linenItems")}>
        <div className="grid gap-4">
          <div className="grid gap-2">
            {linenTypes.error ? (
              <InlineError error={linenTypes.error} onRetry={() => void linenTypes.refetch()} />
            ) : linenTypes.isLoading ? (
              <div className="flex flex-wrap gap-2" role="status" aria-label={t("common.loading")}>
                <Skeleton className="h-8 w-36 rounded-full" />
                <Skeleton className="h-8 w-40 rounded-full" />
              </div>
            ) : (linenTypes.data ?? []).length === 0 ? (
              <p className="text-sm text-muted">{t("laundry.noLinenItems")}</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {(linenTypes.data ?? []).map((lt) => (
                  <span
                    key={lt.id}
                    className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs"
                  >
                    <span className="font-medium text-ink">{lt.name}</span>
                    <code className="text-muted">{lt.code}</code>
                  </span>
                ))}
              </div>
            )}
          </div>
          <div id="new-linen-item" className="grid max-w-xl gap-3 rounded-card border border-line bg-surface p-3">
            <h3 className="text-sm font-semibold text-ink">{t("laundry.newLinenItem")}</h3>
            <div className="grid gap-3 sm:grid-cols-3">
              <Field label={t("common.code")}>
                <Input
                  placeholder={t("common.code")}
                  value={newLinen.code}
                  onChange={(event) => setNewLinen({ ...newLinen, code: event.target.value })}
                />
              </Field>
              <Field label={t("common.name")}>
                <Input
                  placeholder={t("common.name")}
                  value={newLinen.name}
                  onChange={(event) => setNewLinen({ ...newLinen, name: event.target.value })}
                />
              </Field>
              <Field label={t("common.size")}>
                <Input
                  placeholder={t("common.size")}
                  value={newLinen.size}
                  onChange={(event) => setNewLinen({ ...newLinen, size: event.target.value })}
                />
              </Field>
            </div>
            <EntitySelect
              label={t("laundry.inventoryItem")}
              options={(inventoryItems.data ?? []).map((item) => ({
                value: item.id,
                label: item.name,
                description: item.code,
              }))}
              value={newLinen.inventory_item_id}
              onChange={(inventory_item_id) => setNewLinen({ ...newLinen, inventory_item_id })}
              disabled={inventoryItems.isLoading}
              emptyMessage="No inventory items found."
              emptyAction={!inventoryItems.error ? <a href="#inventory" className="font-medium text-brand-strong underline">Create inventory item</a> : undefined}
            />
            <Button
              className="w-40"
              variant="secondary"
              disabled={
                createLinen.isPending ||
                !newLinen.code.trim() ||
                !newLinen.name.trim() ||
                !newLinen.inventory_item_id
              }
              onClick={() => createLinen.mutate()}
            >
              {t("laundry.createLinenItem")}
            </Button>
            {createLinen.error && <InlineError error={createLinen.error} />}
          </div>
        </div>
      </Section>

      <Section title={t("laundry.newJob")}>
        <div id="new-job" className="grid max-w-xl gap-3">
          <EntitySelect
            label={t("common.property")}
            options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
            value={jobForm.property_id}
            onChange={(property_id) => setJobForm({ ...jobForm, property_id })}
            disabled={properties.isLoading}
            emptyMessage="No properties found."
            emptyAction={!properties.error ? <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a> : undefined}
          />
          <Field label={t("laundry.serviceMode")}>
            <Select
              value={jobForm.service_mode}
              onChange={(e) => setJobForm({ ...jobForm, service_mode: e.target.value, provider_id: "" })}
            >
              {["internal", "outsourced"].map((mode) => (
                <option key={mode} value={mode}>
                  {humanizeCode(mode)}
                </option>
              ))}
            </Select>
          </Field>
          {jobForm.service_mode === "outsourced" && (
            <EntitySelect
              label={t("laundry.provider")}
              options={(providers.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
              value={jobForm.provider_id}
              onChange={(provider_id) => setJobForm({ ...jobForm, provider_id })}
              disabled={providers.isLoading}
              emptyMessage="No laundry providers found."
            />
          )}
          <Button
            className="w-40"
            disabled={
              create.isPending ||
              !jobForm.property_id ||
              (jobForm.service_mode === "outsourced" && !jobForm.provider_id)
            }
            onClick={() => create.mutate()}
          >
            {t("laundry.createJob")}
          </Button>
          {create.error && <InlineError error={create.error} />}
        </div>
      </Section>

      {selectedJob && (
        <Section
          title={
            <span className="flex flex-wrap items-center gap-2">
              {t("common.selected")} <CopyText value={selectedJob.job_number} />{" "}
              <StatusBadge status={selectedJob.status} />
            </span>
          }
        >
          <div className="grid max-w-3xl gap-3">
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                onClick={() => action.mutate("dispatch")}
                disabled={action.isPending || !DISPATCH_STATUSES.has(selectedJob.status)}
              >
                {t("laundry.dispatch")}
              </Button>
              <Button
                variant="secondary"
                onClick={() => action.mutate("receive")}
                disabled={action.isPending || selectedJob.status !== "dispatched"}
              >
                {t("laundry.receive")}
              </Button>
              <Button
                variant="secondary"
                onClick={() => action.mutate("complete")}
                disabled={action.isPending || selectedJob.status !== "received"}
              >
                {t("common.complete")}
              </Button>
            </div>
            {action.error && <InlineError error={action.error} />}

            <p className="text-xs text-muted">
              Newly added lines appear below; the job total in the table above reflects the server total after refresh.
            </p>
            {(addedLines[selectedJob.id] ?? []).length > 0 && (
              <div className="overflow-x-auto rounded-card border border-line">
                <table className="w-full text-left text-sm">
                  <caption className="sr-only">{`${t("laundry.addLine")} · ${selectedJob.job_number}`}</caption>
                  <thead>
                    <tr className="border-b border-line bg-canvas/40 text-xs text-muted">
                      <th scope="col" className="px-3 py-2 font-medium">{t("laundry.linenType")}</th>
                      <th scope="col" className="px-3 py-2 font-medium">{t("laundry.conditionCode")}</th>
                      <th scope="col" className="px-3 py-2 font-medium">{t("common.quantity")}</th>
                      <th scope="col" className="px-3 py-2 font-medium">{t("common.unitCost")}</th>
                      <th scope="col" className="px-3 py-2 font-medium">{t("common.total")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(addedLines[selectedJob.id] ?? []).map((line) => (
                      <tr key={line.id} className="border-b border-line/60 last:border-0">
                        <td className="px-3 py-2 text-ink">{line.name}</td>
                        <td className="px-3 py-2"><StatusBadge status={line.condition} /></td>
                        <td className="px-3 py-2 tabular-nums text-ink">{line.quantity}</td>
                        <td className="px-3 py-2 tabular-nums text-muted">{formatMoney(line.unit_cost)}</td>
                        <td className="px-3 py-2 tabular-nums text-ink">{formatMoney(line.total_cost)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <h3 className="mt-2 text-sm font-semibold text-ink">{t("laundry.addLine")}</h3>
            <EntitySelect
              label={t("laundry.linenType")}
              options={(linenTypes.data ?? []).map((lt) => ({ value: lt.id, label: lt.name, description: lt.code }))}
              value={lineForm.linen_type_id}
              onChange={(linen_type_id) => setLineForm({ ...lineForm, linen_type_id })}
              disabled={linenTypes.isLoading || Boolean(linenTypes.error)}
            />
            <Field label={t("laundry.conditionCode")}>
              <Select
                value={lineForm.condition_code}
                onChange={(e) => setLineForm({ ...lineForm, condition_code: e.target.value })}
                disabled={conditions.isLoading || Boolean(conditions.error)}
              >
                {(conditions.data ?? []).map((c) => (
                  <option key={c.code} value={c.code}>
                    {c.name || humanizeCode(c.code)}
                  </option>
                ))}
              </Select>
            </Field>
            {conditions.error && <InlineError error={conditions.error} onRetry={() => void conditions.refetch()} />}
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label={t("common.quantity")}>
                <Input
                  inputMode="decimal"
                  placeholder={t("common.quantity")}
                  value={lineForm.quantity}
                  onChange={(e) => setLineForm({ ...lineForm, quantity: e.target.value })}
                />
              </Field>
              <Field label={t("common.unitCost")}>
                <Input
                  inputMode="decimal"
                  placeholder={t("common.unitCost")}
                  value={lineForm.unit_cost}
                  onChange={(e) => setLineForm({ ...lineForm, unit_cost: e.target.value })}
                />
              </Field>
            </div>
            <Button
              className="w-32"
              variant="secondary"
              disabled={addLine.isPending || !lineForm.linen_type_id || Number(lineForm.quantity) <= 0}
              onClick={() => addLine.mutate({ jobId: selectedJob.id, form: lineForm })}
            >
              {t("laundry.addLine")}
            </Button>
            {addLine.error && <InlineError error={addLine.error} />}
          </div>
        </Section>
      )}
    </div>
  );
}
