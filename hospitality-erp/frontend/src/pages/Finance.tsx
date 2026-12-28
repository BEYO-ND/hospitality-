import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  createApInvoice,
  createJournalEntry,
  listAccountingBooks,
  listAccounts,
  listApInvoices,
  listFinancialPeriods,
  listFinancePayments,
  listJournalEntries,
  listLegalEntities,
  listProperties,
  listSuppliers,
  postJournalEntry,
  recordFinancePayment,
} from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { EntitySelect } from "../components/ui/entity-select";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney, humanizeCode } from "../lib/format";
import { scrollToSection } from "../lib/scroll-to-section";
import { toast } from "../components/ui/toast";
import { t } from "../i18n/messages";
import { CopyText } from "../components/ui/copy-text";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

type JournalRow = Awaited<ReturnType<typeof listJournalEntries>>[number];
type ApRow = Awaited<ReturnType<typeof listApInvoices>>[number];
type PaymentRow = Awaited<ReturnType<typeof listFinancePayments>>[number];

interface Props {
  token: string;
}

/** Visible label above an EntitySelect (which owns its own accessible name). */
function LabelledControl({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid min-w-0 gap-1">
      <span className="text-sm font-medium text-ink">{label}</span>
      {children}
    </div>
  );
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

  useUnsavedChanges(
    !!(journalForm.accounting_book_id || journalForm.financial_period_id || journalForm.posting_date || journalForm.debit_account_id || journalForm.credit_account_id || (journalForm.debit_amount && journalForm.debit_amount !== "0") || (journalForm.credit_amount && journalForm.credit_amount !== "0")) ||
    !!(apForm.property_id || apForm.legal_entity_id || apForm.accounting_book_id || apForm.supplier_id || apForm.invoice_number || apForm.invoice_date || (apForm.total_amount && apForm.total_amount !== "0")) ||
    !!(paymentForm.legal_entity_id || paymentForm.invoice_id || (paymentForm.amount && paymentForm.amount !== "0")),
  );

  const journals = useQuery({ queryKey: ["journal-entries"], queryFn: () => listJournalEntries(token) });
  const aps = useQuery({ queryKey: ["ap-invoices"], queryFn: () => listApInvoices(token) });
  const payments = useQuery({ queryKey: ["finance-payments"], queryFn: () => listFinancePayments(token) });
  const books = useQuery({ queryKey: ["accounting-books"], queryFn: () => listAccountingBooks(token) });
  const periods = useQuery({ queryKey: ["financial-periods"], queryFn: () => listFinancialPeriods(token) });
  const accounts = useQuery({ queryKey: ["accounts"], queryFn: () => listAccounts(token) });
  const legalEntities = useQuery({ queryKey: ["legal-entities"], queryFn: () => listLegalEntities(token) });
  const suppliers = useQuery({ queryKey: ["suppliers"], queryFn: () => listSuppliers(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });

  const accountOptions = (accounts.data ?? [])
    .filter((a) => a.status !== "inactive")
    .map((a) => ({ value: a.id, label: `${a.code} — ${a.name}` }));
  const bookOptions = (books.data ?? []).map((b) => ({ value: b.id, label: `${b.code} — ${b.name}` }));
  const periodOptions = (periods.data ?? [])
    .filter(
      (p) =>
        p.status === "open" &&
        (!journalForm.accounting_book_id || p.accounting_book_id === journalForm.accounting_book_id),
    )
    .map((p) => ({
      value: p.id,
      label: `${p.year}-${String(p.month).padStart(2, "0")}${p.start_date && p.end_date ? ` (${p.start_date} → ${p.end_date})` : ""}`,
    }));
  const entityOptions = (legalEntities.data ?? []).map((e) => ({
    value: e.id,
    label: e.legal_name || e.name || e.code || "",
    description: e.code,
  }));
  const supplierOptions = (suppliers.data ?? [])
    .filter((s) => s.status !== "inactive")
    .map((s) => ({ value: s.id, label: s.name || s.code || "", description: s.code }));
  const apOptions = (aps.data ?? [])
    .filter((row) => row.status !== "paid")
    .map((row) => ({ value: row.id, label: row.invoice_number, description: formatMoney(row.balance) }));

  const debit = Number(journalForm.debit_amount);
  const credit = Number(journalForm.credit_amount);
  const amountsValid =
    journalForm.debit_amount.trim() !== "" &&
    journalForm.credit_amount.trim() !== "" &&
    Number.isFinite(debit) &&
    Number.isFinite(credit) &&
    debit > 0 &&
    Math.abs(debit - credit) < 1e-8;
  const journalComplete =
    !!journalForm.accounting_book_id &&
    !!journalForm.financial_period_id &&
    !!journalForm.posting_date &&
    !!journalForm.debit_account_id &&
    !!journalForm.credit_account_id &&
    amountsValid;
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
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["journal-entries"] });
      const previous = queryClient.getQueryData<JournalRow[]>(["journal-entries"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<JournalRow[]>(["journal-entries"], (rows = []) => [
        { id: tempId, journal_number: "...", posting_date: journalForm.posting_date, status: "draft" } as JournalRow,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: JournalRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["journal-entries"], context.previous);
      }
      toast(_error.message, "error");
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<JournalRow[]>(["journal-entries"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? ({ ...item, ...row } as JournalRow) : item)),
      );
      setJournalForm(emptyJournal);
      toast(t("finance.journalCreated"), "success");
    },
    onSettled: invalidate,
  });
  const postJournal = useMutation({
    mutationFn: (id: string) => postJournalEntry(token, id),
    onSuccess: () => {
      invalidate();
      toast(t("finance.journalPosted"), "success");
    },
  });
  const createAp = useMutation({
    mutationFn: () => createApInvoice(token, apForm),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["ap-invoices"] });
      const previous = queryClient.getQueryData<ApRow[]>(["ap-invoices"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<ApRow[]>(["ap-invoices"], (rows = []) => [
        {
          id: tempId,
          invoice_number: apForm.invoice_number || "...",
          total: apForm.total_amount,
          balance: apForm.total_amount,
          status: "open",
        } as ApRow,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: ApRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["ap-invoices"], context.previous);
      }
      toast(_error.message, "error");
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<ApRow[]>(["ap-invoices"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? ({ ...item, ...row } as ApRow) : item)),
      );
      setApForm(emptyAp);
      toast(t("finance.apCreated"), "success");
    },
    onSettled: invalidate,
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
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["finance-payments"] });
      const previous = queryClient.getQueryData<PaymentRow[]>(["finance-payments"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<PaymentRow[]>(["finance-payments"], (rows = []) => [
        {
          id: tempId,
          payment_type: "ap",
          direction: "outbound",
          amount: paymentForm.amount,
          status: "pending",
        } as PaymentRow,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: PaymentRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["finance-payments"], context.previous);
      }
      toast(_error.message, "error");
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<PaymentRow[]>(["finance-payments"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? ({ ...item, ...row } as PaymentRow) : item)),
      );
      setPaymentForm(emptyPayment);
      toast(t("finance.paymentRecorded"), "success");
    },
    onSettled: invalidate,
  });

  const error = createJournal.error ?? postJournal.error ?? createAp.error ?? createPayment.error;
  const journalError = createJournal.error ?? postJournal.error;
  const lookupError =
    books.error ?? periods.error ?? accounts.error ?? legalEntities.error ?? suppliers.error ?? properties.error;

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("finance.title")}
        subtitle={t("finance.subtitle")}
        actions={<Button variant="secondary" onClick={() => scrollToSection("new-journal")}>{t("finance.newJournal")}</Button>}
      />
      {error && <InlineError error={error} />}
      {lookupError && (
        <div className="grid gap-2">
          {books.error && <InlineError error={books.error} onRetry={() => void books.refetch()} />}
          {periods.error && <InlineError error={periods.error} onRetry={() => void periods.refetch()} />}
          {accounts.error && <InlineError error={accounts.error} onRetry={() => void accounts.refetch()} />}
          {legalEntities.error && <InlineError error={legalEntities.error} onRetry={() => void legalEntities.refetch()} />}
          {suppliers.error && <InlineError error={suppliers.error} onRetry={() => void suppliers.refetch()} />}
          {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
        </div>
      )}

      <Section title={t("finance.journals")}>
        <StatusLegend statuses={["draft", "posted"]} className="mb-3" />
        {journals.error ? (
          <ErrorState message={journals.error.message} onRetry={() => void journals.refetch()} />
        ) : (
          <DataTable
            storageKey="finance-journals"
            caption={t("finance.captionJournals")}
            columns={[
              {
                key: "journal_number",
                header: t("finance.number"),
                sortable: true,
                render: (row) => <CopyText value={row.journal_number} />,
              },
              { key: "posting_date", header: t("finance.date"), sortable: true },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "actions",
                header: t("finance.action"),
                render: (row) =>
                  row.status === "draft" ? (
                    <Button variant="ghost" disabled={postJournal.isPending} onClick={() => postJournal.mutate(row.id)}>
                      {t("finance.post")}
                    </Button>
                  ) : null,
              },
            ]}
            rows={journals.data ?? []}
            rowKey={(row) => row.id}
            loading={journals.isLoading}
            searchable
            emptyTitle={t("finance.emptyJournals")}
            emptyDescription={t("finance.emptyJournalsDesc")}
            emptyAction={
              !journals.error ? (
                <Button variant="secondary" onClick={() => scrollToSection("new-journal")}>
                  {t("finance.createJournal")}
                </Button>
              ) : undefined
            }
          />
        )}
      </Section>

      <Section title={t("finance.newJournal")}>
        <div id="new-journal" className="grid max-w-2xl gap-3">
          <LabelledControl label={t("finance.accountingBook")}>
            <EntitySelect
              label={t("finance.accountingBook")}
              options={bookOptions}
              value={journalForm.accounting_book_id}
              onChange={(accounting_book_id) =>
                setJournalForm({ ...journalForm, accounting_book_id, financial_period_id: "" })
              }
              disabled={books.isLoading || !!books.error}
              emptyMessage={books.error || books.isLoading ? t("common.loading") : "No active accounting books configured."}
              emptyAction={
                !books.error && !books.isLoading ? (
                  <a href="#properties" className="font-medium text-brand-strong underline">
                    Open Property Management
                  </a>
                ) : undefined
              }
            />
          </LabelledControl>
          <LabelledControl label={t("finance.financialPeriod")}>
            <EntitySelect
              label={t("finance.financialPeriod")}
              options={periodOptions}
              value={journalForm.financial_period_id}
              onChange={(financial_period_id) => setJournalForm({ ...journalForm, financial_period_id })}
              disabled={periods.isLoading || !!periods.error || !journalForm.accounting_book_id}
              emptyMessage={
                periods.error || periods.isLoading
                  ? t("common.loading")
                  : journalForm.accounting_book_id
                    ? "No financial periods found for this accounting book."
                    : "Select an accounting book first."
              }
            />
          </LabelledControl>
          <Field label={t("finance.postingDate")}>
            <Input
              type="date"
              value={journalForm.posting_date}
              onChange={(e) => setJournalForm({ ...journalForm, posting_date: e.target.value })}
            />
          </Field>
          <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_10rem] sm:items-end">
            <LabelledControl label={t("finance.debitAccount")}>
              <EntitySelect
                label={t("finance.debitAccount")}
                options={accountOptions}
                value={journalForm.debit_account_id}
                onChange={(debit_account_id) => setJournalForm({ ...journalForm, debit_account_id })}
                disabled={accounts.isLoading || !!accounts.error}
                emptyMessage={accounts.error || accounts.isLoading ? t("common.loading") : "No accounts found."}
              />
            </LabelledControl>
            <Field label={t("finance.debitAmount")}>
              <Input
                inputMode="decimal"
                placeholder={t("finance.debitAmount")}
                value={journalForm.debit_amount}
                onChange={(e) => setJournalForm({ ...journalForm, debit_amount: e.target.value })}
              />
            </Field>
          </div>
          <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_10rem] sm:items-end">
            <LabelledControl label={t("finance.creditAccount")}>
              <EntitySelect
                label={t("finance.creditAccount")}
                options={accountOptions}
                value={journalForm.credit_account_id}
                onChange={(credit_account_id) => setJournalForm({ ...journalForm, credit_account_id })}
                disabled={accounts.isLoading || !!accounts.error}
                emptyMessage={accounts.error || accounts.isLoading ? t("common.loading") : "No accounts found."}
              />
            </LabelledControl>
            <Field label={t("finance.creditAmount")}>
              <Input
                inputMode="decimal"
                placeholder={t("finance.creditAmount")}
                value={journalForm.credit_amount}
                onChange={(e) => setJournalForm({ ...journalForm, credit_amount: e.target.value })}
              />
            </Field>
          </div>
          <p className={amountsValid ? "text-xs text-muted" : "text-xs text-danger"} role="status">
            {t("finance.balancePreview", {
              debit: journalForm.debit_amount || "0",
              credit: journalForm.credit_amount || "0",
            })}
            {!amountsValid ? ` — ${t("finance.balanceMismatch")}` : ` — ${t("finance.balanced")}`}
          </p>
          {journalError && <InlineError error={journalError} />}
          <Button
            className="w-44"
            disabled={createJournal.isPending || !journalComplete}
            onClick={() => createJournal.mutate()}
          >
            {t("finance.createJournal")}
          </Button>
        </div>
      </Section>

      <Section title={t("finance.apInvoices")}>
        {aps.error ? (
          <ErrorState message={aps.error.message} onRetry={() => void aps.refetch()} />
        ) : (
          <DataTable
            storageKey="finance-ap-invoices"
            caption={t("finance.captionAp")}
            columns={[
              {
                key: "invoice_number",
                header: t("finance.number"),
                sortable: true,
                render: (row) => <CopyText value={row.invoice_number} />,
              },
              { key: "total", header: t("common.total"), sortable: true, render: (row) => formatMoney(row.total) },
              { key: "balance", header: t("finance.balance"), sortable: true, render: (row) => formatMoney(row.balance) },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
            ]}
            rows={aps.data ?? []}
            rowKey={(row) => row.id}
            loading={aps.isLoading}
            searchable
            emptyTitle={t("finance.emptyAp")}
            emptyDescription={t("finance.emptyApDesc")}
            emptyAction={
              !aps.error ? (
                <Button variant="secondary" onClick={() => scrollToSection("new-ap-invoice")}>
                  {t("finance.createAp")}
                </Button>
              ) : undefined
            }
          />
        )}
      </Section>

      <Section title={t("finance.newAp")}>
        <div id="new-ap-invoice" className="grid max-w-2xl gap-3">
          <LabelledControl label={t("common.property")}>
            <EntitySelect
              label={t("common.property")}
              options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
              value={apForm.property_id}
              onChange={(property_id) => setApForm({ ...apForm, property_id })}
              disabled={properties.isLoading || !!properties.error}
              emptyMessage={properties.error || properties.isLoading ? t("common.loading") : "No properties available."}
              emptyAction={
                !properties.error && !properties.isLoading ? (
                  <a href="#properties" className="font-medium text-brand-strong underline">
                    Create a property
                  </a>
                ) : undefined
              }
            />
          </LabelledControl>
          <LabelledControl label={t("finance.legalEntity")}>
            <EntitySelect
              label={t("finance.legalEntity")}
              options={entityOptions}
              value={apForm.legal_entity_id}
              onChange={(legal_entity_id) => setApForm({ ...apForm, legal_entity_id })}
              disabled={legalEntities.isLoading || !!legalEntities.error}
              emptyMessage={legalEntities.error || legalEntities.isLoading ? t("common.loading") : "No legal entities found."}
              emptyAction={
                !legalEntities.error && !legalEntities.isLoading ? (
                  <a href="#properties" className="font-medium text-brand-strong underline">
                    Set up legal entity
                  </a>
                ) : undefined
              }
            />
          </LabelledControl>
          <LabelledControl label={t("finance.accountingBook")}>
            <EntitySelect
              label={t("finance.accountingBook")}
              options={bookOptions}
              value={apForm.accounting_book_id}
              onChange={(accounting_book_id) => setApForm({ ...apForm, accounting_book_id })}
              disabled={books.isLoading || !!books.error}
              emptyMessage={books.error || books.isLoading ? t("common.loading") : "No active accounting books configured."}
              emptyAction={
                !books.error && !books.isLoading ? (
                  <a href="#properties" className="font-medium text-brand-strong underline">
                    Open Property Management
                  </a>
                ) : undefined
              }
            />
          </LabelledControl>
          <LabelledControl label={t("finance.supplier")}>
            <EntitySelect
              label={t("finance.supplier")}
              options={supplierOptions}
              value={apForm.supplier_id}
              onChange={(supplier_id) => setApForm({ ...apForm, supplier_id })}
              disabled={suppliers.isLoading || !!suppliers.error}
              emptyMessage={suppliers.error || suppliers.isLoading ? t("common.loading") : "No suppliers available."}
            />
          </LabelledControl>
          <Field label={t("finance.invoiceNumber")}>
            <Input
              placeholder={t("finance.invoiceNumber")}
              value={apForm.invoice_number}
              onChange={(e) => setApForm({ ...apForm, invoice_number: e.target.value })}
            />
          </Field>
          <Field label={t("finance.invoiceDate")}>
            <Input
              type="date"
              value={apForm.invoice_date}
              onChange={(e) => setApForm({ ...apForm, invoice_date: e.target.value })}
            />
          </Field>
          <Field label={t("finance.totalAmount")}>
            <Input
              inputMode="decimal"
              placeholder={t("finance.totalAmount")}
              value={apForm.total_amount}
              onChange={(e) => setApForm({ ...apForm, total_amount: e.target.value })}
            />
          </Field>
          {createAp.error && <InlineError error={createAp.error} />}
          <Button className="w-44" disabled={createAp.isPending} onClick={() => createAp.mutate()}>
            {t("finance.createAp")}
          </Button>
        </div>
      </Section>

      <Section title={t("finance.payments")}>
        {payments.error ? (
          <ErrorState message={payments.error.message} onRetry={() => void payments.refetch()} />
        ) : (
          <DataTable
            storageKey="finance-payments"
            caption={t("finance.captionPayments")}
            columns={[
              {
                key: "payment_type",
                header: t("finance.type"),
                sortable: true,
                render: (row) => humanizeCode(row.payment_type),
              },
              {
                key: "direction",
                header: t("finance.direction"),
                sortable: true,
                render: (row) => humanizeCode(row.direction),
              },
              { key: "amount", header: t("finance.amount"), sortable: true, render: (row) => formatMoney(row.amount) },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
            ]}
            rows={payments.data ?? []}
            rowKey={(row) => row.id}
            loading={payments.isLoading}
            searchable
            emptyTitle={t("finance.emptyPayments")}
            emptyDescription={t("finance.emptyPaymentsDesc")}
            emptyAction={
              !payments.error ? (
                <Button variant="secondary" onClick={() => scrollToSection("new-payment")}>
                  {t("finance.recordPaymentButton")}
                </Button>
              ) : undefined
            }
          />
        )}
      </Section>

      <Section title={t("finance.recordPayment")}>
        <div id="new-payment" className="grid max-w-xl gap-3">
          <LabelledControl label={t("finance.legalEntity")}>
            <EntitySelect
              label={t("finance.legalEntity")}
              options={entityOptions}
              value={paymentForm.legal_entity_id}
              onChange={(legal_entity_id) => setPaymentForm({ ...paymentForm, legal_entity_id })}
              disabled={legalEntities.isLoading || !!legalEntities.error}
              emptyMessage={legalEntities.error || legalEntities.isLoading ? t("common.loading") : "No legal entities found."}
            />
          </LabelledControl>
          <LabelledControl label={t("finance.apInvoice")}>
            <EntitySelect
              label={t("finance.apInvoice")}
              options={apOptions}
              value={paymentForm.invoice_id}
              onChange={(invoice_id) => setPaymentForm({ ...paymentForm, invoice_id })}
              disabled={aps.isLoading || !!aps.error}
              emptyMessage={aps.error || aps.isLoading ? t("common.loading") : "No AP invoices available."}
            />
          </LabelledControl>
          <Field label={t("finance.amount")}>
            <Input
              inputMode="decimal"
              placeholder={t("finance.amount")}
              value={paymentForm.amount}
              onChange={(e) => setPaymentForm({ ...paymentForm, amount: e.target.value })}
            />
          </Field>
          {createPayment.error && <InlineError error={createPayment.error} />}
          <Button className="w-44" disabled={createPayment.isPending} onClick={() => createPayment.mutate()}>
            {t("finance.recordPaymentButton")}
          </Button>
        </div>
      </Section>
    </div>
  );
}
