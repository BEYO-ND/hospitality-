import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { getFolio, postFolioPayment } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Skeleton } from "../components/ui/skeleton";
import { ErrorState } from "../components/feedback/error-state";
import { toast } from "../components/ui/toast";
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
    onSuccess: (data) => {
      setAmount("");
      toast(`Payment posted - balance ${data.balance}`, "success");
      void queryClient.invalidateQueries({ queryKey: ["folio", folioId] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  return (
    <section>
      <h2 className="mb-2 text-lg font-semibold">Folio</h2>
      <form
        className="mb-4 grid max-w-md gap-3"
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
          <p className="text-sm">
            Folio <code className="rounded bg-gray-100 px-1">{folio.data.folio.code}</code> · {folio.data.folio.status} · balance{" "}
            <strong>{folio.data.balance}</strong>
          </p>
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
          <div>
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
                <Input value={amount} onChange={(e) => setAmount(e.target.value)} required />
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
