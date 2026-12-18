import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { addLaundryLine, createLaundryJob, laundryAction, listLaundryJobs } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";

interface Props {
  token: string;
}

const emptyJob = { property_id: "", service_mode: "internal", job_type: "wash", provider_id: "" };
const emptyLine = { linen_type_id: "", condition_code: "used", quantity: "1", unit_cost: "0" };

export function Laundry({ token }: Props) {
  const queryClient = useQueryClient();
  const [jobForm, setJobForm] = useState(emptyJob);
  const [lineForm, setLineForm] = useState(emptyLine);
  const [selected, setSelected] = useState<string | null>(null);

  const jobs = useQuery({ queryKey: ["laundry-jobs"], queryFn: () => listLaundryJobs(token) });
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["laundry-jobs"] });

  const create = useMutation({
    mutationFn: () =>
      createLaundryJob(token, {
        property_id: jobForm.property_id,
        service_mode: jobForm.service_mode,
        job_type: jobForm.job_type,
        provider_id: jobForm.service_mode === "outsourced" && jobForm.provider_id ? jobForm.provider_id : undefined,
      }),
    onSuccess: (row) => {
      setSelected(row.id);
      setJobForm(emptyJob);
      invalidate();
    },
  });
  const addLine = useMutation({ mutationFn: () => addLaundryLine(token, selected!, lineForm), onSuccess: invalidate });
  const action = useMutation({
    mutationFn: (name: "dispatch" | "receive" | "complete") => laundryAction(token, selected!, name),
    onSuccess: invalidate,
  });

  const selectedJob = (jobs.data ?? []).find((row) => row.id === selected);
  const error = create.error ?? addLine.error ?? action.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Laundry</h2>
      {error && <p className="text-sm text-red-700">{error.message}</p>}

      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-gray-200 text-left text-gray-600">
            <th className="py-2 pr-3">Job</th>
            <th className="py-2 pr-3">Mode</th>
            <th className="py-2 pr-3">Status</th>
            <th className="py-2 pr-3">Cost</th>
            <th className="py-2">Select</th>
          </tr>
        </thead>
        <tbody>
          {(jobs.data ?? []).map((row) => (
            <tr key={row.id} className={`border-b border-gray-100 ${selected === row.id ? "bg-blue-50" : ""}`}>
              <td className="py-2 pr-3 font-mono">{row.job_number}</td>
              <td className="py-2 pr-3">{row.service_mode}</td>
              <td className="py-2 pr-3">
                <StatusBadge status={row.status} />
              </td>
              <td className="py-2 pr-3">{formatMoney(row.total_cost)}</td>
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
        <h3 className="text-base font-semibold">New laundry job</h3>
        <Input
          placeholder="Property ID"
          value={jobForm.property_id}
          onChange={(e) => setJobForm({ ...jobForm, property_id: e.target.value })}
        />
        <label className="grid gap-1 text-sm font-medium">
          Service mode
          <select
            className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm"
            value={jobForm.service_mode}
            onChange={(e) => setJobForm({ ...jobForm, service_mode: e.target.value })}
          >
            <option value="internal">internal</option>
            <option value="outsourced">outsourced</option>
          </select>
        </label>
        {jobForm.service_mode === "outsourced" && (
          <Input
            placeholder="Provider ID"
            value={jobForm.provider_id}
            onChange={(e) => setJobForm({ ...jobForm, provider_id: e.target.value })}
          />
        )}
        <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
          Create job
        </Button>
      </div>

      {selectedJob && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">
            Selected <code className="rounded bg-gray-100 px-1">{selectedJob.job_number}</code> · {selectedJob.status}
          </h3>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" onClick={() => action.mutate("dispatch")} disabled={action.isPending}>
              Dispatch
            </Button>
            <Button variant="secondary" onClick={() => action.mutate("receive")} disabled={action.isPending}>
              Receive
            </Button>
            <Button variant="secondary" onClick={() => action.mutate("complete")} disabled={action.isPending}>
              Complete
            </Button>
          </div>
          <h3 className="text-base font-semibold">Add line</h3>
          <Input
            placeholder="Linen type ID"
            value={lineForm.linen_type_id}
            onChange={(e) => setLineForm({ ...lineForm, linen_type_id: e.target.value })}
          />
          <Input
            placeholder="Condition code"
            value={lineForm.condition_code}
            onChange={(e) => setLineForm({ ...lineForm, condition_code: e.target.value })}
          />
          <Input
            placeholder="Quantity"
            value={lineForm.quantity}
            onChange={(e) => setLineForm({ ...lineForm, quantity: e.target.value })}
          />
          <Input
            placeholder="Unit cost"
            value={lineForm.unit_cost}
            onChange={(e) => setLineForm({ ...lineForm, unit_cost: e.target.value })}
          />
          <Button className="w-32" variant="secondary" disabled={addLine.isPending} onClick={() => addLine.mutate()}>
            Add line
          </Button>
        </div>
      )}
    </section>
  );
}
