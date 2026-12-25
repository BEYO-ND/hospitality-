import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  applySubscriptionChange,
  closeBillingPeriod,
  createBillingPeriod,
  createSubscription,
  issueSaasInvoice,
  listBillingModules,
  listBillingPeriods,
  listBillingPlans,
  listProperties,
  listSubscriptions,
  lockBillingPeriod,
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

type SubscriptionRow = Awaited<ReturnType<typeof listSubscriptions>>[number];
type PeriodRow = Awaited<ReturnType<typeof listBillingPeriods>>[number];

interface Props {
  token: string;
}

const today = new Date().toISOString().slice(0, 10);
const monthNames = Array.from({ length: 12 }, (_, i) =>
  new Intl.DateTimeFormat("en", { month: "long" }).format(new Date(2000, i, 1)),
);

const emptySubscription = {
  plan_id: "",
  billing_interval: "monthly",
  base_amount: "0",
  currency_code: "LKR",
  start_date: today,
};
const emptyPeriod = { year: String(new Date().getFullYear()), month: String(new Date().getMonth() + 1) };
const emptyModule = { module_id: "", fee_amount: "0" };
const emptyProperty = { property_id: "", amount: "0" };

export function Billing({ token }: Props) {
  const queryClient = useQueryClient();
  const [subscriptionForm, setSubscriptionForm] = useState(emptySubscription);
  const [periodForm, setPeriodForm] = useState(emptyPeriod);
  const [moduleForm, setModuleForm] = useState(emptyModule);
  const [propertyForm, setPropertyForm] = useState(emptyProperty);
  const [selectedSubscription, setSelectedSubscription] = useState<string | null>(null);
  const [selectedPeriod, setSelectedPeriod] = useState<string | null>(null);
  const [taxRate, setTaxRate] = useState("0");

  const subscriptions = useQuery({ queryKey: ["subscriptions"], queryFn: () => listSubscriptions(token) });
  const periods = useQuery({ queryKey: ["billing-periods"], queryFn: () => listBillingPeriods(token) });
  const plans = useQuery({ queryKey: ["billing-plans"], queryFn: () => listBillingPlans(token) });
  const modules = useQuery({ queryKey: ["billing-modules"], queryFn: () => listBillingModules(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
    void queryClient.invalidateQueries({ queryKey: ["billing-periods"] });
  };

  const selectedSubscriptionRow = (subscriptions.data ?? []).find((row) => row.id === selectedSubscription);
  const selectedPeriodRow = (periods.data ?? []).find((row) => row.id === selectedPeriod);
  const subscriptionValid =
    !!subscriptionForm.plan_id &&
    Number(subscriptionForm.base_amount) >= 0 &&
    subscriptionForm.currency_code.trim().length === 3 &&
    !!subscriptionForm.start_date;
  const periodValid =
    Number.isInteger(Number(periodForm.year)) &&
    Number(periodForm.year) >= 2000 &&
    Number(periodForm.month) >= 1 &&
    Number(periodForm.month) <= 12;

  useUnsavedChanges(
    !!(subscriptionForm.plan_id || (subscriptionForm.base_amount && subscriptionForm.base_amount !== "0") || subscriptionForm.currency_code !== "LKR" || subscriptionForm.start_date !== today || subscriptionForm.billing_interval !== "monthly") ||
    !!(periodForm.year !== String(new Date().getFullYear()) || periodForm.month !== String(new Date().getMonth() + 1)) ||
    !!(moduleForm.module_id || (moduleForm.fee_amount && moduleForm.fee_amount !== "0")) ||
    !!(propertyForm.property_id || (propertyForm.amount && propertyForm.amount !== "0")) ||
    taxRate !== "0",
  );

  const createSub = useMutation({
    mutationFn: () => createSubscription(token, subscriptionForm),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["subscriptions"] });
      const previous = queryClient.getQueryData<SubscriptionRow[]>(["subscriptions"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<SubscriptionRow[]>(["subscriptions"], (rows = []) => [
        {
          id: tempId,
          status: "trial",
          base_amount: subscriptionForm.base_amount,
          billing_interval: subscriptionForm.billing_interval,
        } as SubscriptionRow,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: SubscriptionRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["subscriptions"], context.previous);
      }
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<SubscriptionRow[]>(["subscriptions"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? ({ ...item, ...row } as SubscriptionRow) : item)),
      );
      setSelectedSubscription(row.id);
      setSubscriptionForm(emptySubscription);
    },
    onSettled: invalidate,
  });
  const toggleModule = useMutation({
    mutationFn: () =>
      applySubscriptionChange(token, selectedSubscription!, {
        change_type: "module_toggle",
        to_value: { ...moduleForm, is_enabled: true },
      }),
    onSuccess: invalidate,
  });
  const addProperty = useMutation({
    mutationFn: () =>
      applySubscriptionChange(token, selectedSubscription!, { change_type: "property_add", to_value: propertyForm }),
    onSuccess: invalidate,
  });
  const createPeriod = useMutation({
    mutationFn: () => createBillingPeriod(token, Number(periodForm.year), Number(periodForm.month)),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["billing-periods"] });
      const previous = queryClient.getQueryData<PeriodRow[]>(["billing-periods"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<PeriodRow[]>(["billing-periods"], (rows = []) => [
        { id: tempId, year: Number(periodForm.year), month: Number(periodForm.month), status: "open" } as PeriodRow,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: PeriodRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["billing-periods"], context.previous);
      }
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<PeriodRow[]>(["billing-periods"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? ({ ...item, ...row } as PeriodRow) : item)),
      );
      setSelectedPeriod(row.id);
    },
    onSettled: invalidate,
  });
  const lockPeriod = useMutation({
    mutationFn: () => lockBillingPeriod(token, selectedPeriod!),
    onSuccess: invalidate,
  });
  const closePeriod = useMutation({
    mutationFn: () => closeBillingPeriod(token, selectedPeriod!),
    onSuccess: invalidate,
  });
  const issueInvoice = useMutation({
    mutationFn: () => issueSaasInvoice(token, selectedPeriod!, selectedSubscription!, taxRate),
    onSuccess: invalidate,
  });

  const error =
    createSub.error ??
    toggleModule.error ??
    addProperty.error ??
    createPeriod.error ??
    lockPeriod.error ??
    closePeriod.error ??
    issueInvoice.error;

  return (
    <div className="grid gap-6">
      <PageHeader title={t("billing.title")} subtitle={t("billing.subtitle")} />
      {error && <InlineError error={error} />}

      <Section title={t("billing.subscriptions")}>
        <StatusLegend statuses={["trial","active","past_due","cancelled"]} className="mb-3" />
        <DataTable
          storageKey="billing-subscriptions"
          caption={t("billing.captionSubscriptions")}
          columns={[
            {
              key: "plan_name",
              header: t("billing.plan"),
              render: (row) => (
                <span>
                  {row.plan_name || row.plan_code || t("billing.unknownPlan")}
                  {row.plan_code && <span className="ml-1 text-xs text-muted">({row.plan_code})</span>}
                </span>
              ),
            },
            {
              key: "billing_interval",
              header: t("billing.billingInterval"),
              render: (row) => <span className="capitalize">{row.billing_interval}</span>,
            },
            { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
            {
              key: "base_amount",
              header: t("billing.base"),
              sortable: true,
              render: (row) => formatMoney(row.base_amount),
            },
            {
              key: "select",
              header: t("common.select"),
              render: (row) => (
                <Button variant="ghost" onClick={() => setSelectedSubscription(row.id)}>
                  {selectedSubscription === row.id ? t("common.selected") : t("common.select")}
                </Button>
              ),
            },
          ]}
          rows={subscriptions.data ?? []}
          rowKey={(row) => row.id}
          loading={subscriptions.isLoading}
          searchable
          emptyTitle={t("billing.emptySubscriptions")}
          emptyDescription={t("billing.emptySubscriptionsDesc")}
          emptyAction={
            <Button variant="secondary" onClick={() => scrollToSection("new-subscription")}>
              {t("billing.newSubscription")}
            </Button>
          }
        />
      </Section>

      <Section title={t("billing.newSubscription")}>
        <div id="new-subscription" className="grid max-w-xl gap-3">
          <EntitySelect
            label={t("billing.plan")}
            options={(plans.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
            value={subscriptionForm.plan_id}
            onChange={(plan_id) => {
              const plan = (plans.data ?? []).find((p) => p.id === plan_id);
              setSubscriptionForm({
                ...subscriptionForm,
                plan_id,
                billing_interval: plan?.billing_interval ?? subscriptionForm.billing_interval,
              });
            }}
            disabled={plans.isLoading}
            emptyMessage="No billing plans found."
          />
          <label className="grid gap-1 text-sm font-medium">
            {t("billing.billingInterval")}
            <select
              aria-label={t("billing.billingInterval")}
              className="w-full rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink shadow-sm focus:outline-none focus:ring-2 focus:ring-brand"
              value={subscriptionForm.billing_interval}
              onChange={(e) => setSubscriptionForm({ ...subscriptionForm, billing_interval: e.target.value })}
            >
              <option value="monthly">{t("billing.monthly")}</option>
              <option value="annual">{t("billing.annual")}</option>
            </select>
          </label>
          <Input
            aria-label={t("billing.baseAmount")}
            placeholder={t("billing.baseAmount")}
            value={subscriptionForm.base_amount}
            onChange={(e) => setSubscriptionForm({ ...subscriptionForm, base_amount: e.target.value })}
          />
          <Input
            aria-label={t("billing.currency")}
            placeholder={t("billing.currency")}
            maxLength={3}
            value={subscriptionForm.currency_code}
            onChange={(e) => setSubscriptionForm({ ...subscriptionForm, currency_code: e.target.value.toUpperCase() })}
          />
          <Input
            type="date"
            aria-label={t("billing.startDate")}
            value={subscriptionForm.start_date}
            onChange={(e) => setSubscriptionForm({ ...subscriptionForm, start_date: e.target.value })}
          />
          <Button
            className="w-44"
            disabled={createSub.isPending || !subscriptionValid}
            onClick={() => createSub.mutate()}
          >
            {t("billing.createSubscription")}
          </Button>
        </div>
      </Section>

      {selectedSubscription && (
        <Section
          title={
            <span>
              {t("billing.selectedChanges")} ·{" "}
              {selectedSubscriptionRow?.plan_name || selectedSubscriptionRow?.plan_code || t("billing.unknownPlan")}
            </span>
          }
        >
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap items-end gap-2">
              <EntitySelect
                label={t("billing.module")}
                options={(modules.data ?? []).map((m) => ({ value: m.id, label: m.name, description: m.code }))}
                value={moduleForm.module_id}
                onChange={(module_id) => setModuleForm({ ...moduleForm, module_id })}
                disabled={modules.isLoading}
                emptyMessage="No modules found."
              />
              <Input
                aria-label={t("billing.moduleFee")}
                placeholder={t("billing.moduleFee")}
                value={moduleForm.fee_amount}
                onChange={(e) => setModuleForm({ ...moduleForm, fee_amount: e.target.value })}
              />
              <Button
                variant="secondary"
                onClick={() => toggleModule.mutate()}
                disabled={toggleModule.isPending || !moduleForm.module_id || Number(moduleForm.fee_amount) < 0}
              >
                {t("billing.enableModule")}
              </Button>
            </div>
            <div className="flex flex-wrap items-end gap-2">
              <EntitySelect
                label={t("billing.property")}
                options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
                value={propertyForm.property_id}
                onChange={(property_id) => setPropertyForm({ ...propertyForm, property_id })}
                disabled={properties.isLoading}
                emptyMessage="No properties found."
                emptyAction={<a href="#properties" className="font-medium text-brand-strong underline">Create a property</a>}
              />
              <Input
                aria-label={t("billing.propertyFee")}
                placeholder={t("billing.propertyFee")}
                value={propertyForm.amount}
                onChange={(e) => setPropertyForm({ ...propertyForm, amount: e.target.value })}
              />
              <Button
                variant="secondary"
                onClick={() => addProperty.mutate()}
                disabled={addProperty.isPending || !propertyForm.property_id || Number(propertyForm.amount) < 0}
              >
                {t("billing.addPropertyFee")}
              </Button>
            </div>
          </div>
        </Section>
      )}

      <Section title={t("billing.periods")}>
        <DataTable
          storageKey="billing-periods"
          caption={t("billing.captionPeriods")}
          columns={[
            {
              key: "period",
              header: t("billing.period"),
              render: (row) => `${row.year}-${String(row.month).padStart(2, "0")}`,
            },
            { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
            {
              key: "select",
              header: t("common.select"),
              render: (row) => (
                <Button variant="ghost" onClick={() => setSelectedPeriod(row.id)}>
                  {selectedPeriod === row.id ? t("common.selected") : t("common.select")}
                </Button>
              ),
            },
          ]}
          rows={periods.data ?? []}
          rowKey={(row) => row.id}
          loading={periods.isLoading}
          searchable
          emptyTitle={t("billing.emptyPeriods")}
          emptyDescription={t("billing.emptyPeriodsDesc")}
          emptyAction={
            <Button variant="secondary" onClick={() => scrollToSection("period-actions")}>
              {t("billing.periodActions")}
            </Button>
          }
        />
      </Section>

      <Section title={t("billing.periodActions")}>
        <div id="period-actions" className="grid max-w-xl gap-3">
          {(selectedPeriodRow || selectedSubscriptionRow) && (
            <p className="text-sm text-muted">
              {selectedPeriodRow &&
                `${t("billing.period")}: ${selectedPeriodRow.year}-${String(selectedPeriodRow.month).padStart(2, "0")}`}
              {selectedPeriodRow && selectedSubscriptionRow && " · "}
              {selectedSubscriptionRow &&
                `${t("billing.subscription")}: ${
                  selectedSubscriptionRow.plan_name || selectedSubscriptionRow.plan_code || t("billing.unknownPlan")
                }`}
            </p>
          )}
          <div className="flex flex-wrap items-end gap-2">
            <Input
              aria-label={t("billing.year")}
              placeholder={t("billing.year")}
              value={periodForm.year}
              onChange={(e) => setPeriodForm({ ...periodForm, year: e.target.value })}
            />
            <label className="grid gap-1 text-sm font-medium">
              {t("billing.month")}
              <select
                aria-label={t("billing.month")}
                className="rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink shadow-sm focus:outline-none focus:ring-2 focus:ring-brand"
                value={periodForm.month}
                onChange={(e) => setPeriodForm({ ...periodForm, month: e.target.value })}
              >
                {monthNames.map((name, index) => (
                  <option key={name} value={String(index + 1)}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <Button
              variant="secondary"
              onClick={() => createPeriod.mutate()}
              disabled={createPeriod.isPending || !periodValid}
            >
              {t("billing.createPeriod")}
            </Button>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <Button
              variant="secondary"
              onClick={() => lockPeriod.mutate()}
              disabled={!selectedPeriod || selectedPeriodRow?.status !== "open" || lockPeriod.isPending}
            >
              {t("billing.lock")}
            </Button>
            <Button
              variant="secondary"
              onClick={() => closePeriod.mutate()}
              disabled={!selectedPeriod || selectedPeriodRow?.status !== "locked" || closePeriod.isPending}
            >
              {t("billing.close")}
            </Button>
            <Input
              aria-label={t("billing.taxRate")}
              placeholder={t("billing.taxRate")}
              value={taxRate}
              onChange={(e) => setTaxRate(e.target.value)}
            />
            <Button
              onClick={() => issueInvoice.mutate()}
              disabled={
                !selectedPeriod ||
                selectedPeriodRow?.status !== "open" ||
                !selectedSubscription ||
                Number(taxRate) < 0 ||
                issueInvoice.isPending
              }
            >
              {t("billing.issueInvoice")}
            </Button>
          </div>
        </div>
      </Section>
    </div>
  );
}
