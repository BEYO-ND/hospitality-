import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Printer } from "lucide-react";
import { useState } from "react";
import { getFolio, postFolioPayment, requestIdOf } from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { PageHeader, Section } from "../components/layout/page";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { DataTable } from "../components/ui/data-table";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { DetailSkeleton } from "../components/ui/skeleton";
import { SubmitButton } from "../components/ui/submit-button";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";
import { toast } from "../components/ui/toast";

interface Props {
  token: string;
}

export function FolioDetailPage({ token }: Props) {
  const queryClient = useQueryClient();
  const [folioInput, setFolioInput] = useState("");
  const [folioId, setFolioId] = useState("");
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("cash");

  const folio = useQuery({
    queryKey: ["folio", folioId],
    queryFn: () => getFolio(token, folioId),
    enabled: folioId !== "",
  });
  const pay = useMutation({
    mutationFn: () => postFolioPayment(token, folioId, { method, amount, idempotency_key: `ui-${Date.now()}` }),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["folio", folioId] });
      const previous = queryClient.getQueryData<Awaited<ReturnType<typeof getFolio>>>(["folio", folioId]);
      if (previous) {
        queryClient.setQueryData(["folio", folioId], {
          ...previous,
          balance: (Number(previous.balance) - Number(amount || 0)).toFixed(4),
          payments: [...previous.payments, { id: `pending-${Date.now()}`, method, amount, status: "pending" }],
        });
      }
      return { previous };
    },
    onError: (_error, _variables, context) => {
      if (context?.previous) {
        queryClient.setQueryData(["folio", folioId], context.previous);
      }
      toast(_error.message, "error");
    },
    onSuccess: () => {
      setAmount("");
      toast(t("folio.paymentRecorded"), "success");
    },
    onSettled: () => void queryClient.invalidateQueries({ queryKey: ["folio", folioId] }),
  });

  return (
    <div className="grid gap-6">
      <PageHeader title={t("folio.title")} subtitle={t("folio.subtitle")} />

      <Section title={t("folio.open")}>
        <form
          className="no-print flex max-w-md flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            setFolioId(folioInput);
          }}
        >
          <label className="grid flex-1 gap-1 text-sm font-medium">
            {t("folio.id")}
            <Input value={folioInput} onChange={(e) => setFolioInput(e.target.value)} required />
          </label>
          <Button type="submit" className="w-32">
            {t("folio.load")}
          </Button>
        </form>
      </Section>

      {folio.isLoading && <DetailSkeleton rows={3} />}
      {folio.error && (
        <ErrorState
          message={folio.error.message}
          onRetry={() => void folio.refetch()}
          requestId={requestIdOf(folio.error)}
        />
      )}

      {folio.data && (
        <>
          <Section
            title={t("folio.details")}
            actions={
              <>
                <Button variant="secondary" className="no-print" onClick={() => window.print()}>
                  <Printer size={14} className="mr-1" aria-hidden="true" /> {t("folio.print")}
                </Button>
              </>
            }
          >
            <div className="mb-3 flex flex-wrap items-center gap-2 text-sm">
              <code>{folio.data.folio.code}</code>
              <StatusBadge status={folio.data.folio.status} />
              <span className="text-muted">{t("folio.balance")}</span>
              <strong className="font-display text-lg">{formatMoney(folio.data.balance)}</strong>
            </div>

            <div id="print-section" className="grid gap-5">
              <h1 className="hidden text-xl font-semibold print:block">
                {t("folio.printTitle", { code: folio.data.folio.code })}
              </h1>

              <div>
                <h3 className="mb-1.5">{t("folio.lines")}</h3>
                <DataTable
                  storageKey="folio-lines"
                  minimal
                  paginate={false}
                  caption={t("folio.lines")}
                  columns={[
                    { key: "line_type", header: t("folio.lineType"), sortable: true },
                    {
                      key: "amount",
                      header: t("folio.amount"),
                      sortable: true,
                      render: (line) => <span className="tabular-nums text-ink">{formatMoney(line.amount)}</span>,
                    },
                    { key: "status", header: "Status", render: (line) => <StatusBadge status={line.status} /> },
                  ]}
                  rows={folio.data.lines}
                  rowKey={(line) => line.id}
                  emptyTitle={t("folio.noLines")}
                  emptyDescription={t("folio.noLinesDesc")}
                />
              </div>

              <div>
                <h3 className="mb-1.5">{t("folio.payments")}</h3>
                <DataTable
                  storageKey="folio-payments"
                  minimal
                  paginate={false}
                  caption={t("folio.payments")}
                  columns={[
                    { key: "method", header: t("folio.method"), sortable: true },
                    {
                      key: "amount",
                      header: t("folio.amount"),
                      sortable: true,
                      render: (payment) => <span className="tabular-nums text-ink">{formatMoney(payment.amount)}</span>,
                    },
                    {
                      key: "status",
                      header: "Status",
                      render: (payment) => <StatusBadge status={payment.status} />,
                    },
                  ]}
                  rows={folio.data.payments}
                  rowKey={(payment) => payment.id}
                  emptyTitle={t("folio.noPayments")}
                  emptyDescription={t("folio.noPaymentsDesc")}
                  emptyAction={
                    <Button variant="secondary" onClick={() => scrollToSection("record-payment")}>
                      {t("folio.recordPayment")}
                    </Button>
                  }
                />
              </div>

              <p className="text-right text-sm font-semibold">
                {t("folio.balanceLine", { amount: formatMoney(folio.data.balance) })}
              </p>
            </div>
          </Section>

          <Section title={t("folio.recordPayment")}>
            <form
              id="record-payment"
              className="no-print grid max-w-md gap-3"
              onSubmit={(event) => {
                event.preventDefault();
                if (!pay.isPending) {
                  pay.mutate();
                }
              }}
            >
              <label className="grid gap-1 text-sm font-medium">
                {t("folio.method")}
                <Select value={method} onChange={(e) => setMethod(e.target.value)}>
                  <option value="cash">cash</option>
                  <option value="card">card</option>
                  <option value="bank_transfer">{t("folio.bankTransfer")}</option>
                </Select>
              </label>
              <label className="grid gap-1 text-sm font-medium">
                {t("folio.amount")}
                <Input inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} required />
              </label>
              <SubmitButton type="submit" pending={pay.isPending} className="w-32">
                {t("folio.pay")}
              </SubmitButton>
              {pay.error && <InlineError error={pay.error} />}
            </form>
          </Section>
        </>
      )}
    </div>
  );
}
