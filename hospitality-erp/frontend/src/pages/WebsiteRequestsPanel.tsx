import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock3, XCircle, AlertCircle } from "lucide-react";
import { useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  bookingRequestAction,
  listBookingRequestEvents,
  listBookingRequests,
  listProperties,
  listWebsiteConnections,
  type BookingRequestRow,
} from "../api";
import { Button } from "../components/ui/button";
import { DataTable } from "../components/ui/data-table";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { CopyText } from "../components/ui/copy-text";
import { toast } from "../components/ui/toast";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Skeleton } from "../components/ui/skeleton";
import { formatDate, formatDateTime, formatMoney } from "../lib/format";
import { t } from "../i18n/messages";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

interface Props {
  token: string;
}

const STATUS_OPTIONS = [
  ["", t("websiteRequests.allStatuses")],
  ["received", t("websiteRequests.status.received")],
  ["under_review", t("websiteRequests.status.underReview")],
  ["awaiting_deposit", t("websiteRequests.status.awaitingDeposit")],
  ["additional_information_required", t("websiteRequests.status.additionalInfoRequired")],
  ["alternative_proposed", t("websiteRequests.status.alternativeProposed")],
  ["awaiting_guest_acceptance", t("websiteRequests.status.awaitingGuestAcceptance")],
  ["confirmed", t("websiteRequests.status.confirmed")],
  ["declined", t("websiteRequests.status.declined")],
  ["cancelled", t("websiteRequests.status.cancelled")],
  ["expired", t("websiteRequests.status.expired")],
] as const;

export function WebsiteRequestsPanel({ token }: Props) {
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [propertyFilter, setPropertyFilter] = useState("");
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [note, setNote] = useState("");
  useUnsavedChanges(note.trim() !== "");

  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const connections = useQuery({ queryKey: ["website-connections"], queryFn: () => listWebsiteConnections(token) });
  const requests = useQuery({
    queryKey: ["booking-requests", propertyFilter, statusFilter],
    queryFn: () => listBookingRequests(token, { property_id: propertyFilter || undefined, status: statusFilter || undefined, source: "website" }),
  });
  const summaryRequests = useQuery({
    queryKey: ["booking-requests", "summary"],
    queryFn: () => listBookingRequests(token, { source: "website" }),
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
      toast(t("websiteRequests.success", { action: vars.action.replace("-", " ") }), "success");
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
    const all = summaryRequests.data ?? [];
    return {
      received: all.filter((r) => r.request_status === "received").length,
      review: all.filter((r) => ["under_review", "awaiting_guest_acceptance", "additional_information_required", "alternative_proposed"].includes(r.request_status)).length,
      deposit: all.filter((r) => r.request_status === "awaiting_deposit").length,
      confirmed: all.filter((r) => r.request_status === "confirmed").length,
    };
  }, [summaryRequests.data]);
  const hasFilters = Boolean(search.trim() || statusFilter || propertyFilter);
  const clearFilters = () => {
    setSearch("");
    setStatusFilter("");
    setPropertyFilter("");
  };

  return (
    <div className="grid gap-6">
      {summaryRequests.error && (
        <InlineError error={summaryRequests.error} onRetry={() => void summaryRequests.refetch()} />
      )}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard icon={<Clock3 size={16} />} label="Received" value={counts.received} loading={summaryRequests.isLoading} />
        <StatCard icon={<AlertCircle size={16} />} label="In review" value={counts.review} loading={summaryRequests.isLoading} />
        <StatCard icon={<Clock3 size={16} />} label="Awaiting deposit" value={counts.deposit} loading={summaryRequests.isLoading} />
        <StatCard icon={<CheckCircle2 size={16} />} label="Confirmed" value={counts.confirmed} loading={summaryRequests.isLoading} />
      </div>

      <div className="grid gap-4 rounded-card border border-line bg-surface p-4 md:grid-cols-4">
        <div className="flex flex-wrap gap-2 md:col-span-4">
          {[
            ["", "All"],
            ["received", "Needs review"],
            ["awaiting_deposit", "Awaiting deposit"],
            ["confirmed", "Confirmed"],
          ].map(([value, label]) => (
            <button
              key={value || "all"}
              type="button"
              aria-pressed={statusFilter === value}
              onClick={() => setStatusFilter(value)}
              className={`min-h-10 rounded-full px-4 py-2 text-xs font-medium ring-1 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${statusFilter === value ? "bg-brand-soft text-brand-strong ring-brand/20" : "bg-canvas text-muted ring-line hover:text-ink"}`}
            >
              {label}
            </button>
          ))}
        </div>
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
        <div className="flex items-end gap-2">
          <Button variant="secondary" onClick={clearFilters}>Clear filters</Button>
          <Button variant="ghost" onClick={() => { void requests.refetch(); void events.refetch(); }}>Refresh</Button>
        </div>
      </div>

      {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
      {connections.error && <InlineError error={connections.error} onRetry={() => void connections.refetch()} />}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.7fr)_minmax(320px,1fr)]">
        <div className="min-w-0">
          {requests.isLoading ? (
            <div className="space-y-2">{[1,2,3,4].map((i) => <Skeleton key={i} className="h-12 w-full" />)}</div>
          ) : requests.error ? (
            <ErrorState message={requests.error.message} onRetry={() => void requests.refetch()} />
          ) : rows.length === 0 && hasFilters ? (
            <EmptyState
              title={t("websiteRequests.noMatchTitle")}
              description={t("websiteRequests.noMatchDescription")}
              action={<Button variant="secondary" onClick={clearFilters}>{t("ui.clearFilters")}</Button>}
            />
          ) : rows.length === 0 ? (
            <EmptyState
              title={connections.isLoading ? t("websiteRequests.loading") : !connections.error && (connections.data?.length ?? 0) === 0 ? t("websiteRequests.noConnectionTitle") : t("websiteRequests.emptyTitle")}
              description={!connections.isLoading && !connections.error && (connections.data?.length ?? 0) === 0 ? t("websiteRequests.noConnectionDescription") : t("websiteRequests.emptyDescriptionConnected")}
              action={!connections.isLoading && !connections.error ? <a href="#integrations" className="inline-flex min-h-11 items-center justify-center rounded-full border border-line bg-surface px-4 py-2 text-[13px] font-semibold text-ink hover:border-brand/40 hover:bg-brand-soft/50">{(connections.data?.length ?? 0) === 0 ? t("websiteRequests.noConnectionAction") : t("websiteRequests.openIntegrations")}</a> : undefined}
            />
          ) : (
            <DataTable<BookingRequestRow>
              rows={rows}
              rowKey={(r) => r.id}
              onRowClick={(r) => setSelectedId(r.id)}
              columns={[
                { key: "guest", header: t("websiteRequests.col.guest"), render: (r) => <div><p className="font-medium text-ink">{r.guest_first_name} {r.guest_last_name}</p><p className="text-xs text-muted">{r.guest_email || r.guest_phone || t("websiteRequests.noContact")}</p></div> },
                { key: "property", header: t("websiteRequests.col.property"), render: (r) => <span className="text-sm">{r.property_name || "—"}</span> },
                { key: "dates", header: t("websiteRequests.col.stay"), render: (r) => <span className="text-sm text-muted">{formatDate(r.check_in_date)} → {formatDate(r.check_out_date)}</span> },
                { key: "amount", header: t("websiteRequests.col.total"), render: (r) => <span className="text-sm font-medium">{formatMoney(r.total_amount)} {r.currency_code}</span> },
                { key: "status", header: t("websiteRequests.col.request"), render: (r) => <StatusBadge status={r.request_status} /> },
                { key: "payment", header: t("websiteRequests.col.payment"), render: (r) => <StatusBadge status={r.payment_status} /> },
                { key: "created", header: t("websiteRequests.col.received"), render: (r) => <span className="text-xs text-muted">{formatDateTime(r.created_at)}</span> },
              ]}
            />
          )}
        </div>

        <div className="rounded-card border border-line bg-surface p-5 shadow-card">
          {!selected ? (
            <div className="flex min-h-[220px] flex-col items-center justify-center text-center">
              <div className="rounded-full bg-canvas p-3 text-muted ring-1 ring-line"><Clock3 size={18} /></div>
              <p className="mt-3 text-sm font-medium text-ink">{t("websiteRequests.noneSelectedTitle")}</p>
              <p className="mt-1 text-sm text-muted">{t("websiteRequests.selectPrompt")}</p>
            </div>
          ) : (
            <div className="grid gap-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="type-overline text-muted">{t("websiteRequests.overline")}</p>
                  <h3 className="mt-1 text-lg font-semibold text-ink">{selected.guest_first_name} {selected.guest_last_name}</h3>
                  <p className="mt-1 text-sm text-muted">{selected.property_name || "Property"} · {labelMode(selected.booking_mode)}</p>
                </div>
                <div className="flex flex-wrap justify-end gap-2">
                  <StatusBadge status={selected.request_status} />
                  <StatusBadge status={selected.payment_status} />
                </div>
              </div>

              <dl className="grid grid-cols-1 gap-3 rounded-control border border-line bg-canvas/50 p-3 text-sm sm:grid-cols-2">
                <Detail label="Check-in" value={formatDate(selected.check_in_date)} />
                <Detail label="Check-out" value={formatDate(selected.check_out_date)} />
                <Detail label="Guests" value={`${selected.adults} adult${selected.adults === 1 ? "" : "s"}${selected.children ? `, ${selected.children} child${selected.children === 1 ? "" : "ren"}` : ""}`} />
                <Detail label="Room / category" value={selected.accommodation_unit_name || selected.accommodation_category_name || "Not assigned"} />
                <Detail label="Total" value={`${formatMoney(selected.total_amount)} ${selected.currency_code}`} />
                <Detail label="Deposit" value={`${formatMoney(selected.deposit_amount)} ${selected.currency_code}`} />
                <div className="min-w-0">
                  <dt className="text-xs text-muted">Email</dt>
                  <dd className="mt-0.5 font-medium text-ink">
                    {selected.guest_email ? <CopyText value={selected.guest_email} mono={false} /> : "—"}
                  </dd>
                </div>
                <div className="min-w-0">
                  <dt className="text-xs text-muted">Phone</dt>
                  <dd className="mt-0.5 font-medium text-ink">
                    {selected.guest_phone ? <CopyText value={selected.guest_phone} mono={false} /> : "—"}
                  </dd>
                </div>
              </dl>

              {selected.special_requests && (
                <div className="rounded-control border border-line p-3">
                  <p className="text-xs font-medium uppercase tracking-wide text-muted">{t("websiteRequests.specialRequests")}</p>
                  <p className="mt-2 text-sm text-ink whitespace-pre-wrap">{selected.special_requests}</p>
                </div>
              )}
              {selected.decline_reason && (
                <div className="rounded-control border border-danger/20 bg-danger/5 p-3">
                  <p className="text-xs font-medium uppercase tracking-wide text-danger">{t("websiteRequests.declineReason")}</p>
                  <p className="mt-2 text-sm text-ink whitespace-pre-wrap">{selected.decline_reason}</p>
                </div>
              )}
              {selected.reservation_code && (
                <div className="rounded-control bg-brand-soft/40 px-3 py-2 text-sm ring-1 ring-brand/15">
                  <span className="text-muted">{t("websiteRequests.linkedReservation")}</span>
                  {selected.reservation_id ? (
                    <a href={`#reservations?reservation=${selected.reservation_id}`} className="font-semibold text-brand-strong underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand">{selected.reservation_code}</a>
                  ) : (
                    <span className="font-semibold text-ink">{selected.reservation_code}</span>
                  )}
                  <CopyText value={selected.reservation_code} className="ml-2" />
                </div>
              )}

              <div className="border-t border-line pt-4">
                <Field label={t("websiteRequests.managementNote")}>
                  <Input id="br-note" value={note} onChange={(e) => setNote(e.target.value)} placeholder={t("websiteRequests.managementNotePlaceholder")} />
                </Field>

                <div className="mt-3 flex flex-wrap gap-2">
                  {["received"].includes(selected.request_status) && <Button variant="secondary" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "review", note })}>{t("websiteRequests.markUnderReview")}</Button>}
                  {["received", "under_review", "additional_information_required", "awaiting_guest_acceptance"].includes(selected.request_status) && <Button disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "approve", note })}>{t("websiteRequests.approveNext")}</Button>}
                  {["received", "under_review", "awaiting_deposit", "awaiting_guest_acceptance", "additional_information_required"].includes(selected.request_status) && <Button variant="secondary" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "confirm", note })}>{t("websiteRequests.confirmNow")}</Button>}
                  {selected.request_status === "awaiting_deposit" && <Button variant="secondary" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "deposit-paid", note })}>{t("websiteRequests.markDepositPaid")}</Button>}
                  {!["declined", "cancelled", "expired", "confirmed"].includes(selected.request_status) && <Button variant="ghost" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "decline", reason: note || "Declined by management" })}><XCircle size={14} /> {t("websiteRequests.decline")}</Button>}
                  {!["cancelled", "declined", "expired"].includes(selected.request_status) && <Button variant="ghost" disabled={act.isPending} onClick={() => act.mutate({ id: selected.id, action: "cancel", reason: note || "Cancelled" })}>{t("websiteRequests.cancel")}</Button>}
                </div>
                {act.error && <InlineError error={act.error} className="mt-3" />}
              </div>

              <div className="border-t border-line pt-4">
                <p className="mb-3 text-xs font-medium uppercase tracking-wide text-muted">{t("websiteRequests.activity")}</p>
                {events.isLoading ? (
                  <Skeleton className="h-20 w-full" />
                ) : events.error ? (
                  <InlineError error={events.error} onRetry={() => void events.refetch()} />
                ) : (
                  <div className="max-h-56 space-y-3 overflow-auto pr-1">
                    {(events.data ?? []).length === 0 ? <p className="text-sm text-muted">{t("websiteRequests.noActivity")}</p> : (events.data ?? []).map((ev) => (
                      <div key={ev.id} className="relative border-l-2 border-line pl-3 text-sm">
                        <p className="font-medium capitalize text-ink">{ev.message || ev.event_type.replaceAll("_", " ")}</p>
                        <p className="mt-0.5 text-xs text-muted">{ev.from_status ? ev.from_status.replaceAll("_", " ") : "—"} → {ev.to_status ? ev.to_status.replaceAll("_", " ") : "—"} · {formatDateTime(ev.created_at)}</p>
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

function StatCard({ icon, label, value, loading }: { icon: ReactNode; label: string; value: number; loading?: boolean }) {
  return (
    <div className="flex min-w-0 items-center gap-3 rounded-card border border-line bg-surface px-4 py-3 shadow-card">
      <div className="shrink-0 rounded-control bg-canvas p-2 text-muted ring-1 ring-line">{icon}</div>
      <div className="min-w-0">
        {loading ? <Skeleton className="h-5 w-10" /> : <p className="text-xl font-semibold leading-none text-ink">{value}</p>}
        <p className="mt-1.5 truncate text-xs text-muted">{label}</p>
      </div>
    </div>
  );
}

function Detail({ label, value, breakAll }: { label: string; value: string; breakAll?: boolean }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-muted">{label}</dt>
      <dd className={`mt-0.5 font-medium text-ink ${breakAll ? "break-all" : ""}`}>{value}</dd>
    </div>
  );
}

function labelMode(mode: BookingRequestRow["booking_mode"]) {
  switch (mode) {
    case "request_to_book":
      return "Request to book";
    case "instant_confirmation":
      return "Instant confirmation";
    case "deposit_confirmation":
      return "Deposit confirmation";
    default:
      return mode;
  }
}
