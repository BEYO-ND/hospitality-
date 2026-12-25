import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock3, XCircle, AlertCircle } from "lucide-react";
import { useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  bookingRequestAction,
  listBookingRequestEvents,
  listBookingRequests,
  listProperties,
  type BookingRequestRow,
} from "../api";
import { Button } from "../components/ui/button";
import { DataTable } from "../components/ui/data-table";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { toast } from "../components/ui/toast";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { Skeleton } from "../components/ui/skeleton";
import { formatDate, formatDateTime, formatMoney } from "../lib/format";

interface Props {
  token: string;
}

const STATUS_OPTIONS = [
  ["", "All statuses"],
  ["received", "Received"],
  ["under_review", "Under review"],
  ["awaiting_deposit", "Awaiting deposit"],
  ["confirmed", "Confirmed"],
  ["declined", "Declined"],
  ["cancelled", "Cancelled"],
  ["expired", "Expired"],
] as const;

export function WebsiteRequestsPanel({ token }: Props) {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [propertyFilter, setPropertyFilter] = useState("");
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [note, setNote] = useState("");

  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const requests = useQuery({
    queryKey: ["booking-requests", propertyFilter, statusFilter],
    queryFn: () => listBookingRequests(token, { property_id: propertyFilter || undefined, status: statusFilter || undefined, source: "website" }),
  });
  const events = useQuery({
    queryKey: ["booking-request-events", selectedId],
    queryFn: () => listBookingRequestEvents(token, selectedId!),
    enabled: Boolean(selectedId),
  });

  const act = useMutation({
    mutationFn: (args: { id: string; action: "review" | "approve" | "confirm" | "decline" | "deposit-paid" | "cancel"; note?: string; reason?: string }) =>
      bookingRequestAction(token, args.id, args.action, { note: args.note, reason: args.reason }),
    onSuccess: (_row, vars) => {
      toast(`Request ${vars.action.replace("-", " ")} successful`, "success");
      setNote("");
      void queryClient.invalidateQueries({ queryKey: ["booking-requests"] });
      void queryClient.invalidateQueries({ queryKey: ["booking-request-events", selectedId] });
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const rows = useMemo(() => {
    const all = requests.data ?? [];
    const q = search.trim().toLowerCase();
    if (!q) return all;
    return all.filter((r) =>
      [r.guest_first_name, r.guest_last_name, r.guest_email, r.property_name, r.reservation_code, r.request_status]
        .filter(Boolean)
        .some((v) => String(v).toLowerCase().includes(q)),
    );
  }, [requests.data, search]);

  const selected = rows.find((r) => r.id === selectedId) ?? (requests.data ?? []).find((r) => r.id === selectedId) ?? null;
  const counts = useMemo(() => {
    const all = requests.data ?? [];
    return {
      received: all.filter((r) => r.request_status === "received").length,
      review: all.filter((r) => ["under_review", "awaiting_guest_acceptance"].includes(r.request_status)).length,
      deposit: all.filter((r) => r.request_status === "awaiting_deposit").length,
      confirmed: all.filter((r) => r.request_status === "confirmed").length,
    };
  }, [requests.data]);

  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap gap-3">
        <StatCard icon={<Clock3 size={16} />} label="Received" value={counts.received} />
        <StatCard icon={<AlertCircle size={16} />} label="In review" value={counts.review} />
        <StatCard icon={<Clock3 size={16} />} label="Awaiting deposit" value={counts.deposit} />
        <StatCard icon={<CheckCircle2 size={16} />} label="Confirmed" value={counts.confirmed} />
      </div>

      <div className="grid gap-4 rounded-card border border-line bg-surface p-4 md:grid-cols-4">
        <Field label="Search">
          <Input id="br-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Guest, property, reservation..." />
        </Field>
        <Field label="Property">
          <Select id="br-property" value={propertyFilter} onChange={(e) => setPropertyFilter(e.target.value)}>
            <option value="">All properties</option>
            {(properties.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.code} - {p.name}</option>)}
          </Select>
        </Field>
        <Field label="Status">
          <Select id="br-status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            {STATUS_OPTIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </Select>
        </Field>
        <div className="flex items-end">
          <Button variant="secondary" onClick={() => { setSearch(""); setStatusFilter(""); setPropertyFilter(""); }}>Clear filters</Button>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.7fr)_minmax(320px,1fr)]">
        <div>
          {requests.isLoading ? (
            <div className="space-y-2">{[1,2,3,4].map((i) => <Skeleton key={i} className="h-12 w-full" />)}</div>
          ) : requests.error ? (
            <ErrorState message={requests.error.message} onRetry={() => void requests.refetch()} />
          ) : rows.length === 0 ? (
            <EmptyState title="No website requests" description="New requests submitted from connected property websites will appear here." />
          ) : (
            <DataTable<BookingRequestRow>
              rows={rows}
              rowKey={(r) => r.id}
              onRowClick={(r) => setSelectedId(r.id)}
              columns={[
                { key: "guest", header: "Guest", render: (r) => <div><p className="font-medium text-ink">{r.guest_first_name} {r.guest_last_name}</p><p className="text-xs text-muted">{r.guest_email || r.guest_phone || "No contact"}</p></div> },
                { key: "property", header: "Property", render: (r) => <span className="text-sm">{r.property_name || "—"}</span> },
                { key: "dates", header: "Stay", render: (r) => <span className="text-sm text-muted">{formatDate(r.check_in_date)} → {formatDate(r.check_out_date)}</span> },
                { key: "amount", header: "Total", render: (r) => <span className="text-sm font-medium">{formatMoney(r.total_amount)} {r.currency_code}</span> },
                { key: "status", header: "Request", render: (r) => <StatusBadge status={r.request_status} /> },
                { key: "payment", header: "Payment", render: (r) => <StatusBadge status={r.payment_status} /> },
                { key: "created", header: "Received", render: (r) => <span className="text-xs text-muted">{formatDateTime(r.created_at)}</span> },
              ]}
            />
          )}
        </div>

        <div className="rounded-card border border-line bg-surface p-4 shadow-card">
          {!selected ? (
            <div className="text-sm text-muted">Select a request to review details and take action.</div>
          ) : (
            <div className="grid gap-4">
              <div>
                <p className="type-overline text-muted">Website request</p>
                <h3 className="mt-1 text-lg font-semibold text-ink">{selected.guest_first_name} {selected.guest_last_name}</h3>
                <p className="text-sm text-muted">{selected.property_name} · {selected.source}</p>
              </div>

              <div className="flex flex-wrap gap-2">
                <StatusBadge status={selected.request_status} />
                <StatusBadge status={selected.payment_status} />
              </div>

              <dl className="grid grid-cols-2 gap-3 text-sm">
                <div><dt className="text-muted">Check-in</dt><dd className="font-medium text-ink">{formatDate(selected.check_in_date)}</dd></div>
                <div><dt className="text-muted">Check-out</dt><dd className="font-medium text-ink">{formatDate(selected.check_out_date)}</dd></div>
                <div><dt className="text-muted">Guests</dt><dd className="font-medium text-ink">{selected.adults} adults{selected.children ? `, ${selected.children} children` : ""}</dd></div>
                <div><dt className="text-muted">Room</dt><dd className="font-medium text-ink">{selected.accommodation_unit_name || selected.accommodation_category_name || "—"}</dd></div>
                <div><dt className="text-muted">Total</dt><dd className="font-medium text-ink">{formatMoney(selected.total_amount)} {selected.currency_code}</dd></div>
                <div><dt className="text-muted">Deposit</dt><dd className="font-medium text-ink">{formatMoney(selected.deposit_amount)} {selected.currency_code}</dd></div>
                <div><dt className="text-muted">Email</dt><dd className="font-medium text-ink break-all">{selected.guest_email || "—"}</dd></div>
                <div><dt className="text-muted">Phone</dt><dd className="font-medium text-ink">{selected.guest_phone || "—"}</dd></div>
              </dl>

              {selected.special_requests && <div><p className="text-xs font-medium text-muted uppercase tracking-wide">Special requests</p><p className="mt-1 text-sm text-ink whitespace-pre-wrap">{selected.special_requests}</p></div>}
              {selected.decline_reason && <div><p className="text-xs font-medium text-muted uppercase tracking-wide">Decline reason</p><p className="mt-1 text-sm text-ink whitespace-pre-wrap">{selected.decline_reason}</p></div>}
              {selected.reservation_code && <div className="rounded-control bg-canvas px-3 py-2 text-sm"><span className="text-muted">Linked reservation: </span><span className="font-medium text-ink">{selected.reservation_code}</span></div>}

              <Field label="Management note / reason">
                <Input id="br-note" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Optional note for the guest or audit trail" />
              </Field>

              <div className="flex flex-wrap gap-2">
                {["received"].includes(selected.request_status) && <Button variant="secondary" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "review", note })}>Mark under review</Button>}
                {["received","under_review","additional_information_required","awaiting_guest_acceptance"].includes(selected.request_status) && <Button disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "approve", note })}>Approve / next step</Button>}
                {["received","under_review","awaiting_deposit","awaiting_guest_acceptance","additional_information_required"].includes(selected.request_status) && <Button variant="secondary" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "confirm", note })}>Confirm now</Button>}
                {selected.request_status === "awaiting_deposit" && <Button variant="secondary" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "deposit-paid", note })}>Mark deposit paid</Button>}
                {!["declined","cancelled","expired","confirmed"].includes(selected.request_status) && <Button variant="ghost" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "decline", reason: note || "Declined by management" })}><XCircle size={14} /> Decline</Button>}
                {!["cancelled","declined","expired"].includes(selected.request_status) && <Button variant="ghost" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "cancel", reason: note || "Cancelled" })}>Cancel</Button>}
              </div>

              <div>
                <p className="text-xs font-medium text-muted uppercase tracking-wide mb-2">Activity</p>
                {events.isLoading ? <Skeleton className="h-20 w-full" /> : (
                  <div className="space-y-2 max-h-56 overflow-auto pr-1">
                    {(events.data ?? []).length === 0 ? <p className="text-sm text-muted">No activity yet.</p> : (events.data ?? []).map((ev) => (
                      <div key={ev.id} className="border-l-2 border-line pl-3 text-sm">
                        <p className="text-ink">{ev.message || ev.event_type}</p>
                        <p className="text-xs text-muted">{ev.from_status ? `${ev.from_status} → ${ev.to_status || ""}` : ev.to_status || ""} · {formatDateTime(ev.created_at)}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value }: { icon: ReactNode; label: string; value: number }) {
  return (
    <div className="flex items-center gap-3 rounded-card border border-line bg-surface px-4 py-3 shadow-card min-w-[140px]">
      <div className="text-muted">{icon}</div>
      <div><p className="text-xl font-semibold text-ink">{value}</p><p className="text-xs text-muted">{label}</p></div>
    </div>
  );
}
