import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Printer } from "lucide-react";
import { useState } from "react";
import { getFolio, postFolioPayment } from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Skeleton } from "../components/ui/skeleton";
import { formatMoney } from "../lib/format";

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
          payments: [
            ...previous.payments,
            { id: `pending-${Date.now()}`, method, amount, status: "pending" },
          ],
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
    <section>
      <h2 className="mb-2 text-lg font-semibold">Folio</h2>
      <form
        className="no-print mb-4 grid max-w-md gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          setFolioId(folioInput);
        }}
      >
        <label className="grid gap-1 text-sm font-medium">
          Folio ID
          <Input value={folioInput} onChange={(e) => setFolioInput(e.target.value)} required />
        </label>
        <Button type="submit" className="w-32">
          Load
        </Button>
      </form>

      {folio.isLoading && <Skeleton className="h-24 w-full max-w-md" />}
      {folio.error && <ErrorState message={folio.error.message} onRetry={() => void folio.refetch()} />}

      {folio.data && (
        <div className="grid gap-4">
          <div className="flex items-center justify-between gap-2">
            <p className="text-sm">
              Folio <code className="rounded bg-gray-100 px-1">{folio.data.folio.code}</code> · {folio.data.folio.status} · balance{" "}
              <strong>{formatMoney(folio.data.balance)}</strong>
            </p>
            <Button variant="secondary" className="no-print" onClick={() => window.print()}>
              <Printer size={14} className="mr-1" /> Print
            </Button>
          </div>

          <div id="print-section" className="grid gap-4">
            <h1 className="hidden text-xl font-semibold print:block">Folio {folio.data.folio.code}</h1>
            <div>
              <h3 className="mb-1 text-base font-semibold">Lines</h3>
              <ul className="list-disc pl-5 text-sm">
                {folio.data.lines.map((line) => (
                  <li key={line.id}>
                    {line.line_type}: {formatMoney(line.amount)} ({line.status})
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h3 className="mb-1 text-base font-semibold">Payments</h3>
              <ul className="list-disc pl-5 text-sm">
                {folio.data.payments.map((payment) => (
                  <li key={payment.id}>
                    {payment.method}: {formatMoney(payment.amount)} ({payment.status})
                  </li>
                ))}
              </ul>
            </div>
            <p className="text-right text-sm font-semibold">Balance: {formatMoney(folio.data.balance)}</p>
          </div>

          <div className="no-print">
            <h3 className="mb-1 text-base font-semibold">Record payment</h3>
            <form
              className="grid max-w-md gap-3"
              onSubmit={(event) => {
                event.preventDefault();
                pay.mutate();
              }}
            >
              <label className="grid gap-1 text-sm font-medium">
                Method
                <select
                  className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm"
                  value={method}
                  onChange={(e) => setMethod(e.target.value)}
                >
                  <option value="cash">cash</option>
                  <option value="card">card</option>
                  <option value="bank_transfer">bank_transfer</option>
                </select>
              </label>
              <label className="grid gap-1 text-sm font-medium">
                Amount
                <Input inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} required />
              </label>
              <Button type="submit" disabled={pay.isPending} className="w-32">
                {pay.isPending ? "Paying..." : "Pay"}
              </Button>
              {pay.error && <p className="text-sm text-red-700">{pay.error.message}</p>}
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
