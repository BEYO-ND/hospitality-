import { useState } from "react";
import { getFolio, postFolioPayment, type FolioDetail } from "../api";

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
      await postFolioPayment(token, folioId, {
        method,
        amount,
        idempotency_key: `ui-${Date.now()}`,
      });
      setAmount("");
      setDetail(await getFolio(token, folioId));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment failed");
    }
  }

  return (
    <section>
      <h2>Folio</h2>
      {error && <p className="error">{error}</p>}
      <form onSubmit={load}>
        <label>
          Folio ID
          <input value={folioId} onChange={(e) => setFolioId(e.target.value)} required />
        </label>
        <button type="submit">Load</button>
      </form>
      {detail && (
        <>
          <p>
            Folio <code>{detail.folio.code}</code> · {detail.folio.status} · balance <strong>{detail.balance}</strong>
          </p>
          <h3>Lines</h3>
          <ul>
            {detail.lines.map((line) => (
              <li key={line.id}>
                {line.line_type}: {line.amount} ({line.status})
              </li>
            ))}
          </ul>
          <h3>Payments</h3>
          <ul>
            {detail.payments.map((payment) => (
              <li key={payment.id}>
                {payment.method}: {payment.amount} ({payment.status})
              </li>
            ))}
          </ul>
          <h3>Record payment</h3>
          <form onSubmit={pay}>
            <label>
              Method
              <select value={method} onChange={(e) => setMethod(e.target.value)}>
                <option value="cash">cash</option>
                <option value="card">card</option>
                <option value="bank_transfer">bank_transfer</option>
              </select>
            </label>
            <label>
              Amount
              <input value={amount} onChange={(e) => setAmount(e.target.value)} required />
            </label>
            <button type="submit">Pay</button>
          </form>
        </>
      )}
    </section>
  );
}
