import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { approvePayrollRun, calculatePayrollRun, createPayrollRun, listPayrollRuns, postPayrollRun } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";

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
    onSuccess: (row) => {
      setSelected(row.id);
      setRun(emptyRun);
      invalidate();
    },
  });
  const calculate = useMutation({ mutationFn: () => calculatePayrollRun(token, selected!), onSuccess: invalidate });
  const approve = useMutation({ mutationFn: () => approvePayrollRun(token, selected!), onSuccess: invalidate });
  const post = useMutation({ mutationFn: () => postPayrollRun(token, selected!, journalId), onSuccess: invalidate });

  const selectedRun = (runs.data ?? []).find((row) => row.id === selected);
  const error = create.error ?? calculate.error ?? approve.error ?? post.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">HR · Payroll</h2>
      {error && <p className="text-sm text-red-700">{error.message}</p>}

      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-gray-200 text-left text-gray-600">
            <th className="py-2 pr-3">Run</th>
            <th className="py-2 pr-3">Status</th>
            <th className="py-2 pr-3">Net</th>
            <th className="py-2">Select</th>
          </tr>
        </thead>
        <tbody>
          {(runs.data ?? []).map((row) => (
            <tr key={row.id} className={`border-b border-gray-100 ${selected === row.id ? "bg-blue-50" : ""}`}>
              <td className="py-2 pr-3 font-mono">{row.run_number}</td>
              <td className="py-2 pr-3">
                <StatusBadge status={row.status} />
              </td>
              <td className="py-2 pr-3">{formatMoney(row.total_net)}</td>
              <td className="py-2">
                <Button variant="ghost" onClick={() => setSelected(row.id)}>
                  {selected === row.id ? "Selected" : "Select"}
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New payroll run</h3>
        <Input
          placeholder="Legal entity ID"
          value={run.legal_entity_id}
          onChange={(e) => setRun({ ...run, legal_entity_id: e.target.value })}
        />
        <Input
          placeholder="Accounting book ID"
          value={run.accounting_book_id}
          onChange={(e) => setRun({ ...run, accounting_book_id: e.target.value })}
        />
        <Input
          placeholder="Financial period ID"
          value={run.financial_period_id}
          onChange={(e) => setRun({ ...run, financial_period_id: e.target.value })}
        />
        <Input
          type="date"
          value={run.period_start}
          onChange={(e) => setRun({ ...run, period_start: e.target.value })}
        />
        <Input type="date" value={run.period_end} onChange={(e) => setRun({ ...run, period_end: e.target.value })} />
        <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
          Create run
        </Button>
      </div>

      {selectedRun && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">
            Selected <code className="rounded bg-gray-100 px-1">{selectedRun.run_number}</code> · {selectedRun.status}
          </h3>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" onClick={() => calculate.mutate()} disabled={calculate.isPending}>
              Calculate
            </Button>
            <Button variant="secondary" onClick={() => approve.mutate()} disabled={approve.isPending}>
              Approve
            </Button>
          </div>
          <Input
            placeholder="Posted journal entry ID"
            value={journalId}
            onChange={(e) => setJournalId(e.target.value)}
          />
          <Button className="w-40" onClick={() => post.mutate()} disabled={post.isPending}>
            Post
          </Button>
        </div>
      )}
    </section>
  );
}
