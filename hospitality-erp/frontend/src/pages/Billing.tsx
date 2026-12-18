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
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";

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
    onSuccess: (row) => {
      setSelectedSubscription(row.id);
      setSubscriptionForm(emptySubscription);
      invalidate();
    },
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
    onSuccess: (row) => {
      setSelectedPeriod(row.id);
      invalidate();
    },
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
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">SaaS Billing</h2>
      {error && <p className="text-sm text-red-700">{error.message}</p>}

      <div>
        <h3 className="mb-1 text-base font-semibold">Subscriptions</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">ID</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2 pr-3">Base</th>
              <th className="py-2">Select</th>
            </tr>
          </thead>
          <tbody>
            {(subscriptions.data ?? []).map((row) => (
              <tr
                key={row.id}
                className={`border-b border-gray-100 ${selectedSubscription === row.id ? "bg-blue-50" : ""}`}
              >
                <td className="py-2 pr-3 font-mono text-xs">{row.id}</td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2 pr-3">{formatMoney(row.base_amount)}</td>
                <td className="py-2">
                  <Button variant="ghost" onClick={() => setSelectedSubscription(row.id)}>
                    {selectedSubscription === row.id ? "Selected" : "Select"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New subscription</h3>
        <Input
          placeholder="Plan ID"
          value={subscriptionForm.plan_id}
          onChange={(e) => setSubscriptionForm({ ...subscriptionForm, plan_id: e.target.value })}
        />
        <Input
          placeholder="Base amount"
          value={subscriptionForm.base_amount}
          onChange={(e) => setSubscriptionForm({ ...subscriptionForm, base_amount: e.target.value })}
        />
        <Input
          placeholder="Currency"
          value={subscriptionForm.currency_code}
          onChange={(e) => setSubscriptionForm({ ...subscriptionForm, currency_code: e.target.value })}
        />
        <Input
          type="date"
          value={subscriptionForm.start_date}
          onChange={(e) => setSubscriptionForm({ ...subscriptionForm, start_date: e.target.value })}
        />
        <Button className="w-44" disabled={createSub.isPending} onClick={() => createSub.mutate()}>
          Create subscription
        </Button>
      </div>

      {selectedSubscription && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">Selected subscription changes</h3>
          <div className="flex flex-wrap items-end gap-2">
            <Input
              placeholder="Module ID"
              value={moduleForm.module_id}
              onChange={(e) => setModuleForm({ ...moduleForm, module_id: e.target.value })}
            />
            <Input
              placeholder="Module fee"
              value={moduleForm.fee_amount}
              onChange={(e) => setModuleForm({ ...moduleForm, fee_amount: e.target.value })}
            />
            <Button variant="secondary" onClick={() => toggleModule.mutate()} disabled={toggleModule.isPending}>
              Enable module
            </Button>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <Input
              placeholder="Property ID"
              value={propertyForm.property_id}
              onChange={(e) => setPropertyForm({ ...propertyForm, property_id: e.target.value })}
            />
            <Input
              placeholder="Property fee"
              value={propertyForm.amount}
              onChange={(e) => setPropertyForm({ ...propertyForm, amount: e.target.value })}
            />
            <Button variant="secondary" onClick={() => addProperty.mutate()} disabled={addProperty.isPending}>
              Add property fee
            </Button>
          </div>
        </div>
      )}

      <div>
        <h3 className="mb-1 text-base font-semibold">Billing periods</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Period</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2">Select</th>
            </tr>
          </thead>
          <tbody>
            {(periods.data ?? []).map((row) => (
              <tr key={row.id} className={`border-b border-gray-100 ${selectedPeriod === row.id ? "bg-blue-50" : ""}`}>
                <td className="py-2 pr-3">
                  {row.year}-{String(row.month).padStart(2, "0")}
                </td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2">
                  <Button variant="ghost" onClick={() => setSelectedPeriod(row.id)}>
                    {selectedPeriod === row.id ? "Selected" : "Select"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">Period actions</h3>
        <div className="flex flex-wrap items-end gap-2">
          <Input
            placeholder="Year"
            value={periodForm.year}
            onChange={(e) => setPeriodForm({ ...periodForm, year: e.target.value })}
          />
          <Input
            placeholder="Month"
            value={periodForm.month}
            onChange={(e) => setPeriodForm({ ...periodForm, month: e.target.value })}
          />
          <Button variant="secondary" onClick={() => createPeriod.mutate()} disabled={createPeriod.isPending}>
            Create period
          </Button>
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <Button
            variant="secondary"
            onClick={() => lockPeriod.mutate()}
            disabled={!selectedPeriod || lockPeriod.isPending}
          >
            Lock
          </Button>
          <Button
            variant="secondary"
            onClick={() => closePeriod.mutate()}
            disabled={!selectedPeriod || closePeriod.isPending}
          >
            Close
          </Button>
          <Input placeholder="Tax rate" value={taxRate} onChange={(e) => setTaxRate(e.target.value)} />
          <Button
            onClick={() => issueInvoice.mutate()}
            disabled={!selectedPeriod || !selectedSubscription || issueInvoice.isPending}
          >
            Issue invoice
          </Button>
        </div>
      </div>
    </section>
  );
}
