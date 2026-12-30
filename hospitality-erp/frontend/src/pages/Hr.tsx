import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  approvePayrollRun,
  calculatePayrollRun,
  createPayrollRun,
  listAccountingBooks,
  listFinancialPeriods,
  listJournalEntries,
  listLegalEntities,
  listPayrollRuns,
  postPayrollRun,
} from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { EntitySelect } from "../components/ui/entity-select";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatDate, formatMoney } from "../lib/format";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

type PayrollRun = Awaited<ReturnType<typeof listPayrollRuns>>[number];

interface Props {
  token: string;
}

const emptyRun = {
  legal_entity_id: "",
  accounting_book_id: "",
  financial_period_id: "",
  period_start: "",
  period_end: "",
};

export function Hr({ token }: Props) {
  const queryClient = useQueryClient();
  const [run, setRun] = useState(emptyRun);
  const [selected, setSelected] = useState<string | null>(null);
  const [journalId, setJournalId] = useState("");
  useUnsavedChanges(
    !!run.legal_entity_id ||
      !!run.accounting_book_id ||
      !!run.financial_period_id ||
      !!run.period_start ||
      !!run.period_end ||
      !!journalId,
  );

  const runs = useQuery({ queryKey: ["payroll-runs"], queryFn: () => listPayrollRuns(token) });
  const legalEntities = useQuery({ queryKey: ["legal-entities"], queryFn: () => listLegalEntities(token) });
  const accountingBooks = useQuery({ queryKey: ["accounting-books"], queryFn: () => listAccountingBooks(token) });
  const periods = useQuery({ queryKey: ["financial-periods"], queryFn: () => listFinancialPeriods(token) });
  const journals = useQuery({ queryKey: ["journal-entries"], queryFn: () => listJournalEntries(token) });
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["payroll-runs"] });

  const bookPeriods = (periods.data ?? []).filter(
    (p) =>
      (!run.accounting_book_id || p.accounting_book_id === run.accounting_book_id) &&
      (!p.status || p.status === "open"),
  );
  const postedJournals = (journals.data ?? []).filter((j) => j.status === "posted");
  const runComplete =
    !!run.legal_entity_id &&
    !!run.accounting_book_id &&
    !!run.financial_period_id &&
    !!run.period_start &&
    !!run.period_end &&
    run.period_end >= run.period_start;

  const create = useMutation({
    mutationFn: () => createPayrollRun(token, run),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["payroll-runs"] });
      const previous = queryClient.getQueryData<PayrollRun[]>(["payroll-runs"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<PayrollRun[]>(["payroll-runs"], (rows = []) => [
        { id: tempId, run_number: "PAY-...", status: "draft", total_net: "0" } as PayrollRun,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: PayrollRun[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["payroll-runs"], context.previous);
      }
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<PayrollRun[]>(["payroll-runs"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? row : item)),
      );
      setSelected(row.id);
      setRun(emptyRun);
    },
    onSettled: invalidate,
  });
  const calculate = useMutation({ mutationFn: () => calculatePayrollRun(token, selected!), onSuccess: invalidate });
  const approve = useMutation({ mutationFn: () => approvePayrollRun(token, selected!), onSuccess: invalidate });
  const post = useMutation({ mutationFn: () => postPayrollRun(token, selected!, journalId), onSuccess: invalidate });

  const selectedRun = (runs.data ?? []).find((row) => row.id === selected);
  const actionError = calculate.error ?? approve.error ?? post.error;
  const lookupError = legalEntities.error ?? accountingBooks.error ?? periods.error;

  return (
    <div className="grid gap-6">
      <PageHeader title={t("hr.title")} subtitle={t("hr.subtitle")} />
      {lookupError && (
        <div className="grid gap-2">
          {legalEntities.error && (
            <InlineError error={legalEntities.error} onRetry={() => void legalEntities.refetch()} />
          )}
          {accountingBooks.error && (
            <InlineError error={accountingBooks.error} onRetry={() => void accountingBooks.refetch()} />
          )}
          {periods.error && <InlineError error={periods.error} onRetry={() => void periods.refetch()} />}
        </div>
      )}

      <Section title={t("hr.runs")}>
        {runs.error ? (
          <ErrorState message={runs.error.message} onRetry={() => void runs.refetch()} />
        ) : (
          <DataTable
            storageKey="hr-runs"
            caption={t("hr.captionRuns")}
            columns={[
              {
                key: "run_number",
                header: t("hr.run"),
                sortable: true,
                render: (row) => <span className="font-mono">{row.run_number}</span>,
              },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              { key: "total_net", header: t("hr.net"), sortable: true, render: (row) => formatMoney(row.total_net) },
              {
                key: "select",
                header: t("common.select"),
                render: (row) => (
                  <Button variant="ghost" onClick={() => setSelected(row.id)}>
                    {selected === row.id ? t("common.selected") : t("common.select")}
                  </Button>
                ),
              },
            ]}
            rows={runs.data ?? []}
            rowKey={(row) => row.id}
            loading={runs.isLoading}
            searchable
            emptyTitle={t("hr.emptyRuns")}
            emptyDescription={t("hr.emptyRunsDesc")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("new-run")}>
                {t("hr.createRun")}
              </Button>
            }
          />
        )}
      </Section>

      <Section title={t("hr.newRun")}>
        <div id="new-run" className="grid max-w-2xl gap-3">
          <EntitySelect
            label={t("hr.legalEntity")}
            options={(legalEntities.data ?? []).map((e) => ({
              value: e.id,
              label: e.legal_name || e.name || e.code || "",
              description: e.code,
            }))}
            value={run.legal_entity_id}
            onChange={(legal_entity_id) => setRun({ ...run, legal_entity_id })}
            disabled={legalEntities.isLoading || !!legalEntities.error}
            emptyMessage={legalEntities.error ? t("common.loading") : undefined}
          />
          <EntitySelect
            label={t("hr.accountingBook")}
            options={(accountingBooks.data ?? []).map((b) => ({
              value: b.id,
              label: b.name || b.code || "",
              description: b.code,
            }))}
            value={run.accounting_book_id}
            onChange={(accounting_book_id) =>
              setRun({ ...run, accounting_book_id, financial_period_id: "", period_start: "", period_end: "" })
            }
            disabled={accountingBooks.isLoading || !!accountingBooks.error}
            emptyMessage={accountingBooks.error ? t("common.loading") : undefined}
          />
          <EntitySelect
            label={t("hr.financialPeriod")}
            options={bookPeriods.map((p) => ({
              value: p.id,
              label: `${p.year}-${String(p.month).padStart(2, "0")} (${formatDate(p.start_date)} → ${formatDate(p.end_date)})`,
            }))}
            value={run.financial_period_id}
            onChange={(financial_period_id) => {
              const period = bookPeriods.find((p) => p.id === financial_period_id);
              setRun({
                ...run,
                financial_period_id,
                period_start: period?.start_date ?? run.period_start,
                period_end: period?.end_date ?? run.period_end,
              });
            }}
            disabled={periods.isLoading || !!periods.error || !run.accounting_book_id}
            placeholder={run.accounting_book_id ? t("hr.choosePeriod") : t("hr.chooseBookFirst")}
            emptyMessage={periods.error ? t("common.loading") : undefined}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label={t("hr.periodStart")}>
              <Input
                type="date"
                value={run.period_start}
                onChange={(e) => setRun({ ...run, period_start: e.target.value })}
              />
            </Field>
            <Field label={t("hr.periodEnd")}>
              <Input
                type="date"
                value={run.period_end}
                onChange={(e) => setRun({ ...run, period_end: e.target.value })}
              />
            </Field>
          </div>
          {run.period_start && run.period_end && run.period_end < run.period_start && (
            <p className="text-sm text-danger" role="alert">
              {t("hr.periodOrderError")}
            </p>
          )}
          {create.error && <InlineError error={create.error} onRetry={() => create.mutate()} />}
          <Button className="w-40" disabled={create.isPending || !runComplete} onClick={() => create.mutate()}>
            {t("hr.createRun")}
          </Button>
        </div>
      </Section>

      {selectedRun && (
        <Section
          title={
            <span className="flex flex-wrap items-center gap-2">
              {t("common.selected")} <code>{selectedRun.run_number}</code> · <StatusBadge status={selectedRun.status} />
            </span>
          }
        >
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                onClick={() => calculate.mutate()}
                disabled={calculate.isPending || (selectedRun.status !== "draft" && selectedRun.status !== "calculated")}
              >
                {t("hr.calculate")}
              </Button>
              <Button
                variant="secondary"
                onClick={() => approve.mutate()}
                disabled={approve.isPending || selectedRun.status !== "calculated"}
              >
                {t("hr.approve")}
              </Button>
            </div>
            {journals.error && <InlineError error={journals.error} onRetry={() => void journals.refetch()} />}
            {actionError && <InlineError error={actionError} />}
            <EntitySelect
              label={t("hr.journalEntry")}
              options={postedJournals.map((j) => ({
                value: j.id,
                label: `${j.journal_number} · ${j.posting_date}`,
              }))}
              value={journalId}
              onChange={setJournalId}
              disabled={journals.isLoading || !!journals.error}
              placeholder={postedJournals.length ? t("hr.chooseJournal") : t("hr.noPostedJournals")}
              emptyMessage={journals.isLoading || journals.error ? t("common.loading") : "No posted journal entries found."}
              emptyAction={
                journals.isLoading || journals.error ? undefined : (
                  <a href="#finance" className="font-medium text-brand-strong underline">
                    Open Finance
                  </a>
                )
              }
            />
            <Button
              className="w-40"
              onClick={() => post.mutate()}
              disabled={post.isPending || !journalId || selectedRun.status !== "approved"}
            >
              {t("hr.post")}
            </Button>
          </div>
        </Section>
      )}
    </div>
  );
}
