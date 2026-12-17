import { useState } from "react";
import { getFolio, postFolioPayment, type FolioDetail } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";

interface Props {
  token: string;
}

export function FolioDetailPage({ token }: Props) {
  const [folioId, setFolioId] = useState("");
  const [detail, setDetail] = useState<FolioDetail | null>(null);
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("cash");
  const [error, setError] = useState<string | null>(null);

  async function load(event: React.FormEvent) {
    event.preventDefault();
    try {
      setDetail(await getFolio(token, folioId));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load folio");
    }
  }

  async function pay(event: React.FormEvent) {
    event.preventDefault();
    try {
      await postFolioPayment(token, folioId, { method, amount, idempotency_key: `ui-${Date.now()}` });
      setAmount("");
      setDetail(await getFolio(token, folioId));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment failed");
    }
  }

  return (
    <section>
      <h2 className="mb-2 text-lg font-semibold">Folio</h2>
      {error && <p className="text-sm text-red-700">{error}</p>}
      <form onSubmit={load} className="mb-4 grid max-w-md gap-3">
        <label className="grid gap-1 text-sm font-medium">
          Folio ID
          <Input value={folioId} onChange={(e) => setFolioId(e.target.value)} required />
        </label>
        <Button type="submit" className="w-32">
          Load
        </Button>
      </form>
      {detail && (
        <div className="grid gap-4">
          <p className="text-sm">
            Folio <code className="rounded bg-gray-100 px-1">{detail.folio.code}</code> · {detail.folio.status} · balance{" "}
            <strong>{detail.balance}</strong>
          </p>
          <div>
            <h3 className="mb-1 text-base font-semibold">Lines</h3>
            <ul className="list-disc pl-5 text-sm">
              {detail.lines.map((line) => (
                <li key={line.id}>
                  {line.line_type}: {line.amount} ({line.status})
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="mb-1 text-base font-semibold">Payments</h3>
            <ul className="list-disc pl-5 text-sm">
              {detail.payments.map((payment) => (
                <li key={payment.id}>
                  {payment.method}: {payment.amount} ({payment.status})
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="mb-1 text-base font-semibold">Record payment</h3>
            <form onSubmit={pay} className="grid max-w-md gap-3">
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
              <Button type="submit" className="w-32">
                Pay
              </Button>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
