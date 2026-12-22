import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  applySubscriptionChange,
  closeBillingPeriod,
  createBillingPeriod,
  createSubscription,
  issueSaasInvoice,
  listBillingPeriods,
  listSubscriptions,
  lockBillingPeriod,
} from "../api";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney } from "../lib/format";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";

type SubscriptionRow = Awaited<ReturnType<typeof listSubscriptions>>[number];
type PeriodRow = Awaited<ReturnType<typeof listBillingPeriods>>[number];

interface Props {
  token: string;
}

const emptySubscription = {
  plan_id: "",
  billing_interval: "monthly",
  base_amount: "0",
  currency_code: "EUR",
  start_date: "",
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
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["subscriptions"] });
    void queryClient.invalidateQueries({ queryKey: ["billing-periods"] });
  };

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
        <DataTable
          storageKey="billing-subscriptions"
          caption={t("billing.captionSubscriptions")}
          columns={[
            {
              key: "id",
              header: t("billing.id"),
              render: (row) => <span className="font-mono text-xs">{row.id}</span>,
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
          <Input
            placeholder={t("billing.planId")}
            value={subscriptionForm.plan_id}
            onChange={(e) => setSubscriptionForm({ ...subscriptionForm, plan_id: e.target.value })}
          />
          <Input
            placeholder={t("billing.baseAmount")}
            value={subscriptionForm.base_amount}
            onChange={(e) => setSubscriptionForm({ ...subscriptionForm, base_amount: e.target.value })}
          />
          <Input
            placeholder={t("billing.currency")}
            value={subscriptionForm.currency_code}
            onChange={(e) => setSubscriptionForm({ ...subscriptionForm, currency_code: e.target.value })}
          />
          <Input
            type="date"
            aria-label={t("billing.startDate")}
            value={subscriptionForm.start_date}
            onChange={(e) => setSubscriptionForm({ ...subscriptionForm, start_date: e.target.value })}
          />
          <Button className="w-44" disabled={createSub.isPending} onClick={() => createSub.mutate()}>
            {t("billing.createSubscription")}
          </Button>
        </div>
      </Section>

      {selectedSubscription && (
        <Section title={t("billing.selectedChanges")}>
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap items-end gap-2">
              <Input
                placeholder={t("billing.moduleId")}
                value={moduleForm.module_id}
                onChange={(e) => setModuleForm({ ...moduleForm, module_id: e.target.value })}
              />
              <Input
                placeholder={t("billing.moduleFee")}
                value={moduleForm.fee_amount}
                onChange={(e) => setModuleForm({ ...moduleForm, fee_amount: e.target.value })}
              />
              <Button variant="secondary" onClick={() => toggleModule.mutate()} disabled={toggleModule.isPending}>
                {t("billing.enableModule")}
              </Button>
            </div>
            <div className="flex flex-wrap items-end gap-2">
              <Input
                placeholder={t("billing.propertyId")}
                value={propertyForm.property_id}
                onChange={(e) => setPropertyForm({ ...propertyForm, property_id: e.target.value })}
              />
              <Input
                placeholder={t("billing.propertyFee")}
                value={propertyForm.amount}
                onChange={(e) => setPropertyForm({ ...propertyForm, amount: e.target.value })}
              />
              <Button variant="secondary" onClick={() => addProperty.mutate()} disabled={addProperty.isPending}>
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
            { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
            {
              key: "select",
              header: "Select",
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
          <div className="flex flex-wrap items-end gap-2">
            <Input
              placeholder={t("billing.year")}
              value={periodForm.year}
              onChange={(e) => setPeriodForm({ ...periodForm, year: e.target.value })}
            />
            <Input
              placeholder={t("billing.month")}
              value={periodForm.month}
              onChange={(e) => setPeriodForm({ ...periodForm, month: e.target.value })}
            />
            <Button variant="secondary" onClick={() => createPeriod.mutate()} disabled={createPeriod.isPending}>
              {t("billing.createPeriod")}
            </Button>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <Button
              variant="secondary"
              onClick={() => lockPeriod.mutate()}
              disabled={!selectedPeriod || lockPeriod.isPending}
            >
              {t("billing.lock")}
            </Button>
            <Button
              variant="secondary"
              onClick={() => closePeriod.mutate()}
              disabled={!selectedPeriod || closePeriod.isPending}
            >
              {t("billing.close")}
            </Button>
            <Input placeholder={t("billing.taxRate")} value={taxRate} onChange={(e) => setTaxRate(e.target.value)} />
            <Button
              onClick={() => issueInvoice.mutate()}
              disabled={!selectedPeriod || !selectedSubscription || issueInvoice.isPending}
            >
              {t("billing.issueInvoice")}
            </Button>
          </div>
        </div>
      </Section>
    </div>
  );
}
