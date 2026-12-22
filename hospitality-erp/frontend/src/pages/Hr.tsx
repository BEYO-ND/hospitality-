import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { approvePayrollRun, calculatePayrollRun, createPayrollRun, listPayrollRuns, postPayrollRun } from "../api";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney } from "../lib/format";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";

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

  const runs = useQuery({ queryKey: ["payroll-runs"], queryFn: () => listPayrollRuns(token) });
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["payroll-runs"] });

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
  const error = create.error ?? calculate.error ?? approve.error ?? post.error;

  return (
    <div className="grid gap-6">
      <PageHeader title={t("hr.title")} subtitle={t("hr.subtitle")} />
      {error && <InlineError error={error} />}

      <Section title={t("hr.runs")}>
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
      </Section>

      <Section title={t("hr.newRun")}>
        <div id="new-run" className="grid max-w-xl gap-3">
          <Input
            placeholder={t("hr.legalEntityId")}
            value={run.legal_entity_id}
            onChange={(e) => setRun({ ...run, legal_entity_id: e.target.value })}
          />
          <Input
            placeholder={t("hr.accountingBookId")}
            value={run.accounting_book_id}
            onChange={(e) => setRun({ ...run, accounting_book_id: e.target.value })}
          />
          <Input
            placeholder={t("hr.financialPeriodId")}
            value={run.financial_period_id}
            onChange={(e) => setRun({ ...run, financial_period_id: e.target.value })}
          />
          <Input
            type="date"
            aria-label={t("hr.periodStart")}
            value={run.period_start}
            onChange={(e) => setRun({ ...run, period_start: e.target.value })}
          />
          <Input
            type="date"
            aria-label={t("hr.periodEnd")}
            value={run.period_end}
            onChange={(e) => setRun({ ...run, period_end: e.target.value })}
          />
          <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
            {t("hr.createRun")}
          </Button>
        </div>
      </Section>

      {selectedRun && (
        <Section
          title={
            <span className="flex flex-wrap items-center gap-2">
              {t("common.selected")} <code>{selectedRun.run_number}</code> · {selectedRun.status}
            </span>
          }
        >
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap gap-2">
              <Button variant="secondary" onClick={() => calculate.mutate()} disabled={calculate.isPending}>
                {t("hr.calculate")}
              </Button>
              <Button variant="secondary" onClick={() => approve.mutate()} disabled={approve.isPending}>
                {t("hr.approve")}
              </Button>
            </div>
            <Input placeholder={t("hr.journalId")} value={journalId} onChange={(e) => setJournalId(e.target.value)} />
            <Button className="w-40" onClick={() => post.mutate()} disabled={post.isPending}>
              {t("hr.post")}
            </Button>
          </div>
        </Section>
      )}
    </div>
  );
}
