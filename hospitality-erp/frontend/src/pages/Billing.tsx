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
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { EntitySelect } from "../components/ui/entity-select";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney, humanizeCode } from "../lib/format";
import { t } from "../i18n/messages";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { scrollToSection } from "../lib/scroll-to-section";

type SubscriptionRow = Awaited<ReturnType<typeof listSubscriptions>>[number];
type PeriodRow = Awaited<ReturnType<typeof listBillingPeriods>>[number];

interface Props {
  token: string;
}

/** Visible label above controls that render their own internal label/action. */
function LabelledControl({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid min-w-0 gap-1">
      <span className="text-sm font-medium text-ink">{label}</span>
      {children}
    </div>
  );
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
  const subscriptionError = createSub.error;
  const changesError = toggleModule.error ?? addProperty.error;
  const periodActionError = createPeriod.error ?? lockPeriod.error ?? closePeriod.error ?? issueInvoice.error;
  const lookupError = plans.error ?? modules.error ?? properties.error;

  return (
    <div className="grid gap-6">
      <PageHeader title={t("billing.title")} subtitle={t("billing.subtitle")} />
      {error && <InlineError error={error} />}
      {lookupError && (
        <div className="grid gap-2">
          {plans.error && <InlineError error={plans.error} onRetry={() => void plans.refetch()} />}
          {modules.error && <InlineError error={modules.error} onRetry={() => void modules.refetch()} />}
          {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
        </div>
      )}

      <Section title={t("billing.subscriptions")}>
        <StatusLegend statuses={["trial", "active", "past_due", "cancelled"]} className="mb-3" />
        {subscriptions.error ? (
          <ErrorState message={subscriptions.error.message} onRetry={() => void subscriptions.refetch()} />
        ) : (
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
                render: (row) => <span className="capitalize">{humanizeCode(row.billing_interval)}</span>,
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
              !subscriptions.error ? (
                <Button variant="secondary" onClick={() => scrollToSection("new-subscription")}>
                  {t("billing.newSubscription")}
                </Button>
              ) : undefined
            }
          />
        )}
      </Section>

      <Section title={t("billing.newSubscription")}>
        <div id="new-subscription" className="grid max-w-2xl gap-3 sm:grid-cols-2">
          <LabelledControl label={t("billing.plan")}>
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
              disabled={plans.isLoading || !!plans.error}
              emptyMessage={plans.error || plans.isLoading ? t("common.loading") : "No billing plans found."}
            />
          </LabelledControl>
          <Field label={t("billing.billingInterval")}>
            <Select
              aria-label={t("billing.billingInterval")}
              value={subscriptionForm.billing_interval}
              onChange={(e) => setSubscriptionForm({ ...subscriptionForm, billing_interval: e.target.value })}
            >
              <option value="monthly">{t("billing.monthly")}</option>
              <option value="annual">{t("billing.annual")}</option>
            </Select>
          </Field>
          <Field label={t("billing.baseAmount")}>
            <Input
              inputMode="decimal"
              placeholder={t("billing.baseAmount")}
              value={subscriptionForm.base_amount}
              onChange={(e) => setSubscriptionForm({ ...subscriptionForm, base_amount: e.target.value })}
            />
          </Field>
          <div className="w-full sm:w-28">
            <Field label={t("billing.currency")}>
              <Input
                maxLength={3}
                placeholder={t("billing.currency")}
                value={subscriptionForm.currency_code}
                onChange={(e) => setSubscriptionForm({ ...subscriptionForm, currency_code: e.target.value.toUpperCase() })}
              />
            </Field>
          </div>
          <Field label={t("billing.startDate")}>
            <Input
              type="date"
              value={subscriptionForm.start_date}
              onChange={(e) => setSubscriptionForm({ ...subscriptionForm, start_date: e.target.value })}
            />
          </Field>
          {subscriptionError && <InlineError error={subscriptionError} />}
          <div className="flex items-end">
            <Button
              className="w-44"
              disabled={createSub.isPending || !subscriptionValid}
              onClick={() => createSub.mutate()}
            >
              {t("billing.createSubscription")}
            </Button>
          </div>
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
          <div className="grid gap-3">
            <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_9rem_auto] sm:items-end">
              <LabelledControl label={t("billing.module")}>
                <EntitySelect
                  label={t("billing.module")}
                  options={(modules.data ?? []).map((m) => ({ value: m.id, label: m.name, description: m.code }))}
                  value={moduleForm.module_id}
                  onChange={(module_id) => setModuleForm({ ...moduleForm, module_id })}
                  disabled={modules.isLoading || !!modules.error}
                  emptyMessage={modules.error || modules.isLoading ? t("common.loading") : "No modules found."}
                />
              </LabelledControl>
              <Field label={t("billing.moduleFee")}>
                <Input
                  inputMode="decimal"
                  placeholder={t("billing.moduleFee")}
                  value={moduleForm.fee_amount}
                  onChange={(e) => setModuleForm({ ...moduleForm, fee_amount: e.target.value })}
                />
              </Field>
              <Button
                variant="secondary"
                onClick={() => toggleModule.mutate()}
                disabled={toggleModule.isPending || !moduleForm.module_id || Number(moduleForm.fee_amount) < 0}
              >
                {t("billing.enableModule")}
              </Button>
            </div>
            <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_9rem_auto] sm:items-end">
              <LabelledControl label={t("billing.property")}>
                <EntitySelect
                  label={t("billing.property")}
                  options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
                  value={propertyForm.property_id}
                  onChange={(property_id) => setPropertyForm({ ...propertyForm, property_id })}
                  disabled={properties.isLoading || !!properties.error}
                  emptyMessage={properties.error || properties.isLoading ? t("common.loading") : "No properties found."}
                  emptyAction={
                    !properties.error && !properties.isLoading ? (
                      <a href="#properties" className="font-medium text-brand-strong underline">
                        Create a property
                      </a>
                    ) : undefined
                  }
                />
              </LabelledControl>
              <Field label={t("billing.propertyFee")}>
                <Input
                  inputMode="decimal"
                  placeholder={t("billing.propertyFee")}
                  value={propertyForm.amount}
                  onChange={(e) => setPropertyForm({ ...propertyForm, amount: e.target.value })}
                />
              </Field>
              <Button
                variant="secondary"
                onClick={() => addProperty.mutate()}
                disabled={addProperty.isPending || !propertyForm.property_id || Number(propertyForm.amount) < 0}
              >
                {t("billing.addPropertyFee")}
              </Button>
            </div>
            {changesError && <InlineError error={changesError} />}
          </div>
        </Section>
      )}

      <Section title={t("billing.periods")}>
        {periods.error ? (
          <ErrorState message={periods.error.message} onRetry={() => void periods.refetch()} />
        ) : (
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
              !periods.error ? (
                <Button variant="secondary" onClick={() => scrollToSection("period-actions")}>
                  {t("billing.periodActions")}
                </Button>
              ) : undefined
            }
          />
        )}
      </Section>

      <Section title={t("billing.periodActions")}>
        <div id="period-actions" className="grid gap-3">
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
          <div className="grid gap-3 sm:grid-cols-[8rem_minmax(0,1fr)_auto] sm:items-end">
            <Field label={t("billing.year")}>
              <Input
                type="number"
                inputMode="numeric"
                placeholder={t("billing.year")}
                value={periodForm.year}
                onChange={(e) => setPeriodForm({ ...periodForm, year: e.target.value })}
              />
            </Field>
            <Field label={t("billing.month")}>
              <Select
                aria-label={t("billing.month")}
                value={periodForm.month}
                onChange={(e) => setPeriodForm({ ...periodForm, month: e.target.value })}
              >
                {monthNames.map((name, index) => (
                  <option key={name} value={String(index + 1)}>
                    {name}
                  </option>
                ))}
              </Select>
            </Field>
            <Button
              variant="secondary"
              onClick={() => createPeriod.mutate()}
              disabled={createPeriod.isPending || !periodValid}
            >
              {t("billing.createPeriod")}
            </Button>
          </div>
          <div className="grid gap-3 sm:grid-cols-[auto_auto_8rem_auto] sm:items-end">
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
            <Field label={t("billing.taxRate")}>
              <Input
                inputMode="decimal"
                placeholder={t("billing.taxRate")}
                value={taxRate}
                onChange={(e) => setTaxRate(e.target.value)}
              />
            </Field>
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
          {periodActionError && <InlineError error={periodActionError} />}
        </div>
      </Section>
    </div>
  );
}
