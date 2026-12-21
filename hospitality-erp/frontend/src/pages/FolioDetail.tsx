import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Printer } from "lucide-react";
import { useState } from "react";
import { getFolio, postFolioPayment, requestIdOf } from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { PageHeader, Section } from "../components/layout/page";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { Skeleton } from "../components/ui/skeleton";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";
import { t } from "../i18n/messages";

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
    },
    onSuccess: () => setAmount(""),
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

      {folio.isLoading && <Skeleton className="h-24 w-full max-w-md" />}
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
                <ul className="divide-y divide-line/60 rounded-card border border-line text-sm">
                  {folio.data.lines.map((line) => (
                    <li key={line.id} className="flex items-center justify-between gap-3 px-3 py-2">
                      <span>{line.line_type}</span>
                      <span className="flex items-center gap-3">
                        <span className="tabular-nums text-ink">{formatMoney(line.amount)}</span>
                        <StatusBadge status={line.status} />
                      </span>
                    </li>
                  ))}
                  {folio.data.lines.length === 0 && <li className="px-3 py-2 text-muted">{t("folio.noLines")}</li>}
                </ul>
              </div>

              <div>
                <h3 className="mb-1.5">{t("folio.payments")}</h3>
                <ul className="divide-y divide-line/60 rounded-card border border-line text-sm">
                  {folio.data.payments.map((payment) => (
                    <li key={payment.id} className="flex items-center justify-between gap-3 px-3 py-2">
                      <span>{payment.method}</span>
                      <span className="flex items-center gap-3">
                        <span className="tabular-nums text-ink">{formatMoney(payment.amount)}</span>
                        <StatusBadge status={payment.status} />
                      </span>
                    </li>
                  ))}
                  {folio.data.payments.length === 0 && (
                    <li className="px-3 py-2 text-muted">{t("folio.noPayments")}</li>
                  )}
                </ul>
              </div>

              <p className="text-right text-sm font-semibold">
                {t("folio.balanceLine", { amount: formatMoney(folio.data.balance) })}
              </p>
            </div>
          </Section>

          <Section title={t("folio.recordPayment")}>
            <form
              className="no-print grid max-w-md gap-3"
              onSubmit={(event) => {
                event.preventDefault();
                pay.mutate();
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
              <Button type="submit" disabled={pay.isPending} className="w-32">
                {pay.isPending ? t("folio.paying") : t("folio.pay")}
              </Button>
              {pay.error && <p className="text-sm text-danger">{pay.error.message}</p>}
            </form>
          </Section>
        </>
      )}
    </div>
  );
}
