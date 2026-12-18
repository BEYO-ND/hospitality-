import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  createApInvoice,
  createJournalEntry,
  listApInvoices,
  listFinancePayments,
  listJournalEntries,
  postJournalEntry,
  recordFinancePayment,
} from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { UuidInput } from "../components/ui/uuid-input";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";

interface Props {
  token: string;
}

const emptyJournal = {
  accounting_book_id: "",
  financial_period_id: "",
  posting_date: "",
  debit_account_id: "",
  debit_amount: "0",
  credit_account_id: "",
  credit_amount: "0",
};

const emptyAp = {
  property_id: "",
  legal_entity_id: "",
  accounting_book_id: "",
  supplier_id: "",
  invoice_number: "",
  invoice_date: "",
  total_amount: "0",
};

const emptyPayment = { legal_entity_id: "", invoice_id: "", amount: "0" };

export function Finance({ token }: Props) {
  const queryClient = useQueryClient();
  const [journalForm, setJournalForm] = useState(emptyJournal);
  const [apForm, setApForm] = useState(emptyAp);
  const [paymentForm, setPaymentForm] = useState(emptyPayment);

  const journals = useQuery({ queryKey: ["journal-entries"], queryFn: () => listJournalEntries(token) });
  const aps = useQuery({ queryKey: ["ap-invoices"], queryFn: () => listApInvoices(token) });
  const payments = useQuery({ queryKey: ["finance-payments"], queryFn: () => listFinancePayments(token) });
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["journal-entries"] });
    void queryClient.invalidateQueries({ queryKey: ["ap-invoices"] });
    void queryClient.invalidateQueries({ queryKey: ["finance-payments"] });
  };

  const createJournal = useMutation({
    mutationFn: () =>
      createJournalEntry(token, {
        accounting_book_id: journalForm.accounting_book_id,
        financial_period_id: journalForm.financial_period_id,
        posting_date: journalForm.posting_date,
        source_module: "ui",
        idempotency_key: `ui-${Date.now()}`,
        lines: [
          { account_id: journalForm.debit_account_id, debit_amount: journalForm.debit_amount },
          { account_id: journalForm.credit_account_id, credit_amount: journalForm.credit_amount },
        ],
      }),
    onSuccess: () => {
      setJournalForm(emptyJournal);
      invalidate();
    },
  });
  const postJournal = useMutation({ mutationFn: (id: string) => postJournalEntry(token, id), onSuccess: invalidate });
  const createAp = useMutation({
    mutationFn: () => createApInvoice(token, apForm),
    onSuccess: () => {
      setApForm(emptyAp);
      invalidate();
    },
  });
  const createPayment = useMutation({
    mutationFn: () =>
      recordFinancePayment(token, {
        legal_entity_id: paymentForm.legal_entity_id,
        payment_type: "ap",
        amount: paymentForm.amount,
        paid_at: new Date().toISOString(),
        source_module: "ui",
        idempotency_key: `ui-${Date.now()}`,
        allocations: [{ kind: "ap", invoice_id: paymentForm.invoice_id, amount: paymentForm.amount }],
      }),
    onSuccess: () => {
      setPaymentForm(emptyPayment);
      invalidate();
    },
  });

  const error = createJournal.error ?? postJournal.error ?? createAp.error ?? createPayment.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Finance</h2>
      {error && <p className="text-sm text-red-700">{error.message}</p>}

      <div>
        <h3 className="mb-1 text-base font-semibold">Journal entries</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Number</th>
              <th className="py-2 pr-3">Date</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2">Action</th>
            </tr>
          </thead>
          <tbody>
            {(journals.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3 font-mono">{row.journal_number}</td>
                <td className="py-2 pr-3">{row.posting_date}</td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2">
                  {row.status === "draft" && (
                    <Button variant="ghost" disabled={postJournal.isPending} onClick={() => postJournal.mutate(row.id)}>
                      Post
                    </Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New balanced journal</h3>
        <UuidInput
          placeholder="Accounting book ID"
          value={journalForm.accounting_book_id}
          onChange={(e) => setJournalForm({ ...journalForm, accounting_book_id: e.target.value })}
        />
        <UuidInput
          placeholder="Financial period ID"
          value={journalForm.financial_period_id}
          onChange={(e) => setJournalForm({ ...journalForm, financial_period_id: e.target.value })}
        />
        <Input
          type="date"
          value={journalForm.posting_date}
          onChange={(e) => setJournalForm({ ...journalForm, posting_date: e.target.value })}
        />
        <div className="flex flex-wrap items-end gap-2">
          <UuidInput
            placeholder="Debit account ID"
            value={journalForm.debit_account_id}
            onChange={(e) => setJournalForm({ ...journalForm, debit_account_id: e.target.value })}
          />
          <Input
            placeholder="Debit amount"
            value={journalForm.debit_amount}
            onChange={(e) => setJournalForm({ ...journalForm, debit_amount: e.target.value })}
          />
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <UuidInput
            placeholder="Credit account ID"
            value={journalForm.credit_account_id}
            onChange={(e) => setJournalForm({ ...journalForm, credit_account_id: e.target.value })}
          />
          <Input
            placeholder="Credit amount"
            value={journalForm.credit_amount}
            onChange={(e) => setJournalForm({ ...journalForm, credit_amount: e.target.value })}
          />
        </div>
        <Button className="w-44" disabled={createJournal.isPending} onClick={() => createJournal.mutate()}>
          Create journal
        </Button>
      </div>

      <div>
        <h3 className="mb-1 text-base font-semibold">AP invoices</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Number</th>
              <th className="py-2 pr-3">Total</th>
              <th className="py-2 pr-3">Balance</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {(aps.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3 font-mono">{row.invoice_number}</td>
                <td className="py-2 pr-3">{formatMoney(row.total)}</td>
                <td className="py-2 pr-3">{formatMoney(row.balance)}</td>
                <td className="py-2">
                  <StatusBadge status={row.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New AP invoice</h3>
        <UuidInput
          placeholder="Property ID"
          value={apForm.property_id}
          onChange={(e) => setApForm({ ...apForm, property_id: e.target.value })}
        />
        <UuidInput
          placeholder="Legal entity ID"
          value={apForm.legal_entity_id}
          onChange={(e) => setApForm({ ...apForm, legal_entity_id: e.target.value })}
        />
        <UuidInput
          placeholder="Accounting book ID"
          value={apForm.accounting_book_id}
          onChange={(e) => setApForm({ ...apForm, accounting_book_id: e.target.value })}
        />
        <UuidInput
          placeholder="Supplier ID"
          value={apForm.supplier_id}
          onChange={(e) => setApForm({ ...apForm, supplier_id: e.target.value })}
        />
        <Input
          placeholder="Invoice number"
          value={apForm.invoice_number}
          onChange={(e) => setApForm({ ...apForm, invoice_number: e.target.value })}
        />
        <Input
          type="date"
          value={apForm.invoice_date}
          onChange={(e) => setApForm({ ...apForm, invoice_date: e.target.value })}
        />
        <Input
          placeholder="Total amount"
          value={apForm.total_amount}
          onChange={(e) => setApForm({ ...apForm, total_amount: e.target.value })}
        />
        <Button className="w-44" disabled={createAp.isPending} onClick={() => createAp.mutate()}>
          Create AP invoice
        </Button>
      </div>

      <div>
        <h3 className="mb-1 text-base font-semibold">Payments</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Type</th>
              <th className="py-2 pr-3">Direction</th>
              <th className="py-2 pr-3">Amount</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {(payments.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3">{row.payment_type}</td>
                <td className="py-2 pr-3">{row.direction}</td>
                <td className="py-2 pr-3">{formatMoney(row.amount)}</td>
                <td className="py-2">
                  <StatusBadge status={row.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New AP payment allocated to an invoice</h3>
        <UuidInput
          placeholder="Legal entity ID"
          value={paymentForm.legal_entity_id}
          onChange={(e) => setPaymentForm({ ...paymentForm, legal_entity_id: e.target.value })}
        />
        <UuidInput
          placeholder="AP invoice ID"
          value={paymentForm.invoice_id}
          onChange={(e) => setPaymentForm({ ...paymentForm, invoice_id: e.target.value })}
        />
        <Input
          placeholder="Amount"
          value={paymentForm.amount}
          onChange={(e) => setPaymentForm({ ...paymentForm, amount: e.target.value })}
        />
        <Button className="w-44" disabled={createPayment.isPending} onClick={() => createPayment.mutate()}>
          Record payment
        </Button>
      </div>
    </section>
  );
}
