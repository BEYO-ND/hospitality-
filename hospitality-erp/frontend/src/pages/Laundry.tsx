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
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { EntitySelect } from "../components/ui/entity-select";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney } from "../lib/format";
import { t } from "../i18n/messages";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { scrollToSection } from "../lib/scroll-to-section";
import { toast } from "../components/ui/toast";

type LaundryJob = Awaited<ReturnType<typeof listLaundryJobs>>[number];

interface Props {
  token: string;
}

const emptyJob = { property_id: "", service_mode: "internal", job_type: "wash", provider_id: "" };
const emptyLine = { linen_type_id: "", condition_code: "used", quantity: "1", unit_cost: "0" };

export function Laundry({ token }: Props) {
  const queryClient = useQueryClient();
  const [jobForm, setJobForm] = useState(emptyJob);
  const [lineForm, setLineForm] = useState(emptyLine);
  const [selected, setSelected] = useState<string | null>(null);
  const [newLinen, setNewLinen] = useState({ code: "", name: "", size: "", inventory_item_id: "" });

  const jobs = useQuery({ queryKey: ["laundry-jobs"], queryFn: () => listLaundryJobs(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const providers = useQuery({ queryKey: ["laundry-providers"], queryFn: () => listLaundryProviders(token) });
  const linenTypes = useQuery({ queryKey: ["linen-types"], queryFn: () => listLinenTypes(token) });
  const conditions = useQuery({ queryKey: ["linen-conditions"], queryFn: () => listLinenConditions(token) });
  const inventoryItems = useQuery({ queryKey: ["inventory-items"], queryFn: () => listInventoryItems(token) });
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["laundry-jobs"] });

  useUnsavedChanges(
    !!jobForm.property_id || !!jobForm.provider_id || jobForm.service_mode !== "internal" ||
    !!lineForm.linen_type_id || (lineForm.quantity && lineForm.quantity !== "1") || (lineForm.unit_cost && lineForm.unit_cost !== "0") || lineForm.condition_code !== "clean" ||
    !!newLinen.code || !!newLinen.name || !!newLinen.size || !!newLinen.inventory_item_id,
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
      setNewLinen({ code: "", name: "", size: "", inventory_item_id: "" });
      void queryClient.invalidateQueries({ queryKey: ["linen-types"] });
    },
    onError: (error: Error) => {
      toast(error.message, "error");
    },
  });
  const addLine = useMutation({ mutationFn: () => addLaundryLine(token, selected!, lineForm), onSuccess: invalidate });
  const action = useMutation({
    mutationFn: (name: "dispatch" | "receive" | "complete") => laundryAction(token, selected!, name),
    onSuccess: invalidate,
  });

  const selectedJob = (jobs.data ?? []).find((row) => row.id === selected);
  const error = create.error ?? addLine.error ?? action.error;

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("laundry.title")}
        subtitle={t("laundry.subtitle")}
        actions={<Button onClick={() => scrollToSection("new-job")}>{t("laundry.createJob")}</Button>}
      />
      {error && <InlineError error={error} />}

      <Section title={t("laundry.jobs")}>
        <StatusLegend statuses={["pending","dispatched","received","completed","cancelled"]} className="mb-3" />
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
      </Section>

      <Section title={t("laundry.linenItems")}>
        <div className="grid gap-4">
          <div className="flex flex-wrap gap-2">
            {(linenTypes.data ?? []).length === 0 ? (
              <p className="text-sm text-muted">{t("laundry.noLinenItems")}</p>
            ) : (
              (linenTypes.data ?? []).map((lt) => (
                <span
                  key={lt.id}
                  className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs"
                >
                  <span className="font-medium text-ink">{lt.name}</span>
                  <code className="text-muted">{lt.code}</code>
                </span>
              ))
            )}
          </div>
          <div id="new-linen-item" className="grid max-w-xl gap-2 rounded-card border border-line bg-surface p-3">
            <h3 className="text-sm font-semibold">{t("laundry.newLinenItem")}</h3>
            <div className="grid gap-2 sm:grid-cols-2">
              <Input
                aria-label={t("common.code")}
                placeholder={t("common.code")}
                value={newLinen.code}
                onChange={(event) => setNewLinen({ ...newLinen, code: event.target.value })}
              />
              <Input
                aria-label={t("common.name")}
                placeholder={t("common.name")}
                value={newLinen.name}
                onChange={(event) => setNewLinen({ ...newLinen, name: event.target.value })}
              />
              <Input
                aria-label={t("common.size")}
                placeholder={t("common.size")}
                value={newLinen.size}
                onChange={(event) => setNewLinen({ ...newLinen, size: event.target.value })}
              />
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
              emptyAction={<a href="#inventory" className="font-medium text-brand-strong underline">Create inventory item</a>}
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
            emptyAction={<a href="#properties" className="font-medium text-brand-strong underline">Create a property</a>}
          />
          <label className="grid gap-1 text-sm font-medium">
            {t("laundry.serviceMode")}
            <select
              className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
              value={jobForm.service_mode}
              onChange={(e) => setJobForm({ ...jobForm, service_mode: e.target.value })}
            >
              <option value="internal">internal</option>
              <option value="outsourced">outsourced</option>
            </select>
          </label>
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
        </div>
      </Section>

      {selectedJob && (
        <Section
          title={
            <span className="flex flex-wrap items-center gap-2">
              {t("common.selected")} <code>{selectedJob.job_number}</code> · {selectedJob.status}
            </span>
          }
        >
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap gap-2">
              <Button variant="secondary" onClick={() => action.mutate("dispatch")} disabled={action.isPending}>
                {t("laundry.dispatch")}
              </Button>
              <Button variant="secondary" onClick={() => action.mutate("receive")} disabled={action.isPending}>
                {t("laundry.receive")}
              </Button>
              <Button variant="secondary" onClick={() => action.mutate("complete")} disabled={action.isPending}>
                {t("common.complete")}
              </Button>
            </div>
            <h3 className="mt-2">{t("laundry.addLine")}</h3>
            <EntitySelect
              label={t("laundry.linenType")}
              options={(linenTypes.data ?? []).map((lt) => ({ value: lt.id, label: lt.name, description: lt.code }))}
              value={lineForm.linen_type_id}
              onChange={(linen_type_id) => setLineForm({ ...lineForm, linen_type_id })}
              disabled={linenTypes.isLoading}
            />
            <label className="grid gap-1 text-sm font-medium">
              {t("laundry.conditionCode")}
              <select
                aria-label={t("laundry.conditionCode")}
                className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
                value={lineForm.condition_code}
                onChange={(e) => setLineForm({ ...lineForm, condition_code: e.target.value })}
              >
                {(conditions.data ?? []).map((c) => (
                  <option key={c.code} value={c.code}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
            <Input
              aria-label={t("common.quantity")}
              placeholder={t("common.quantity")}
              value={lineForm.quantity}
              onChange={(e) => setLineForm({ ...lineForm, quantity: e.target.value })}
            />
            <Input
              aria-label={t("common.unitCost")}
              placeholder={t("common.unitCost")}
              value={lineForm.unit_cost}
              onChange={(e) => setLineForm({ ...lineForm, unit_cost: e.target.value })}
            />
            <Button
              className="w-32"
              variant="secondary"
              disabled={addLine.isPending || !lineForm.linen_type_id || Number(lineForm.quantity) <= 0}
              onClick={() => addLine.mutate()}
            >
              {t("laundry.addLine")}
            </Button>
          </div>
        </Section>
      )}
    </div>
  );
}
