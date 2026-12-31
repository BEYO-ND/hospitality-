import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CalendarDays, ChevronLeft, ChevronRight, Clock3, Users } from "lucide-react";
import { listReservations, type Reservation } from "../api";
import { Button } from "../components/ui/button";
import { DayView } from "../components/ui/day-view";
import { PageHeader, Section } from "../components/layout/page";
import { cn } from "../lib/utils";
import { isoDate, todayIso } from "../lib/dates";
import { t } from "../i18n/messages";
import { InlineError } from "../components/feedback/inline-error";

interface Props {
  token: string;
}

const WEEKDAYS = t("calendar.weekdays").split(", ");
const MAX_CHIPS = 3;

function monthGrid(month: Date): Date[] {
  const first = new Date(month.getFullYear(), month.getMonth(), 1);
  const offset = (first.getDay() + 6) % 7; // Monday-first
  const start = new Date(first);
  start.setDate(first.getDate() - offset);
  return Array.from({ length: 42 }, (_, i) => {
    const d = new Date(start);
    d.setDate(start.getDate() + i);
    return d;
  });
}

function shiftMonth(month: Date, delta: number): Date {
  return new Date(month.getFullYear(), month.getMonth() + delta, 1);
}

function statusChipClass(status: string): string {
  switch (status) {
    case "confirmed":
      return "border-success/25 bg-success/10 text-ink";
    case "checked_in":
      return "border-brand/25 bg-brand-soft/80 text-ink";
    case "checked_out":
      return "border-line bg-canvas text-muted";
    case "cancelled":
      return "border-danger/20 bg-danger/10 text-danger";
    case "no_show":
      return "border-warning/30 bg-warning/10 text-ink";
    case "tentative":
      return "border-accent/30 bg-accent-soft/80 text-ink";
    default:
      return "border-line bg-surface text-ink";
  }
}

function statusDot(status: string): string {
  switch (status) {
    case "confirmed": return "bg-success";
    case "checked_in": return "bg-brand";
    case "checked_out": return "bg-muted";
    case "cancelled": return "bg-danger";
    case "no_show": return "bg-warning";
    case "tentative": return "bg-accent";
    default: return "bg-muted";
  }
}

function guestLabel(row: Reservation): string {
  return row.guest_name || row.code;
}

export function Calendar({ token }: Props) {
  const [cursor, setCursor] = useState(() => new Date());
  const [selectedIso, setSelectedIso] = useState(() => todayIso());
  const [dayViewOpen, setDayViewOpen] = useState(false);

  const reservationsQuery = useQuery({
    queryKey: ["calendar-reservations"],
    queryFn: () => listReservations(token),
  });
  const reservations = useMemo(() => reservationsQuery.data ?? [], [reservationsQuery.data]);
  const days = useMemo(() => monthGrid(cursor), [cursor]);
  const today = todayIso();

  const selectedReservations = useMemo(
    () => reservations.filter((row) => row.check_in_date <= selectedIso && selectedIso < row.check_out_date),
    [reservations, selectedIso],
  );
  const selectedArrivals = useMemo(() => reservations.filter((row) => row.check_in_date === selectedIso), [reservations, selectedIso]);
  const selectedDepartures = useMemo(() => reservations.filter((row) => row.check_out_date === selectedIso), [reservations, selectedIso]);

  const monthLabel = cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" });
  const selectedDate = new Date(selectedIso + "T00:00:00");
  const monthStart = isoDate(new Date(cursor.getFullYear(), cursor.getMonth(), 1));
  const monthEnd = isoDate(new Date(cursor.getFullYear(), cursor.getMonth() + 1, 1));
  const monthReservations = reservations.filter((row) => row.check_in_date < monthEnd && row.check_out_date > monthStart);
  const monthArrivals = reservations.filter((row) => row.check_in_date >= monthStart && row.check_in_date < monthEnd).length;
  const monthDepartures = reservations.filter((row) => row.check_out_date >= monthStart && row.check_out_date < monthEnd).length;

  return (
    <div className="grid gap-4">
      <PageHeader
        title={t("calendar.title")}
        subtitle={t("calendar.subtitle")}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="secondary" aria-label={t("calendar.previousMonth")} onClick={() => setCursor((c) => shiftMonth(c, -1))}>
              <ChevronLeft size={16} aria-hidden="true" />
            </Button>
            <Button variant="secondary" onClick={() => { const now = new Date(); setCursor(now); setSelectedIso(todayIso()); }}>
              <CalendarDays size={16} aria-hidden="true" />
              {t("ui.today")}
            </Button>
            <Button variant="secondary" aria-label={t("calendar.nextMonth")} onClick={() => setCursor((c) => shiftMonth(c, 1))}>
              <ChevronRight size={16} aria-hidden="true" />
            </Button>
          </div>
        }
      />

      {reservationsQuery.error ? (
        <InlineError error={reservationsQuery.error} onRetry={() => void reservationsQuery.refetch()} />
      ) : null}

      <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-card border border-line bg-surface px-4 py-3 shadow-card"><p className="text-xs font-medium uppercase tracking-wide text-muted">{t("calendar.staysThisMonth")}</p><p className="mt-1 text-2xl font-semibold text-ink">{monthReservations.length}</p></div>
        <div className="rounded-card border border-line bg-surface px-4 py-3 shadow-card"><p className="text-xs font-medium uppercase tracking-wide text-muted">{t("calendar.arrivals")}</p><p className="mt-1 text-2xl font-semibold text-ink">{monthArrivals}</p></div>
        <div className="rounded-card border border-line bg-surface px-4 py-3 shadow-card"><p className="text-xs font-medium uppercase tracking-wide text-muted">{t("calendar.departures")}</p><p className="mt-1 text-2xl font-semibold text-ink">{monthDepartures}</p></div>
        <div className="rounded-card border border-line bg-surface px-4 py-3 shadow-card"><p className="text-xs font-medium uppercase tracking-wide text-muted">{t("calendar.selectedDayStays")}</p><p className="mt-1 text-2xl font-semibold text-ink">{selectedReservations.length}</p></div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_320px]">
        <div className="overflow-hidden rounded-card border border-line bg-surface shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-canvas/40 px-4 py-3">
            <div>
              <p className="text-lg font-semibold tracking-tight text-ink">{monthLabel}</p>
              <p className="text-xs text-muted">{t("calendar.clickToOpen")}</p>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-xs text-muted">
              <span className="inline-flex items-center gap-1.5"><span aria-hidden="true" className="h-2.5 w-2.5 rounded-full bg-brand-soft ring-1 ring-brand/30" />{t("calendar.legendOccupied")}</span>
              <span className="inline-flex items-center gap-1.5"><span aria-hidden="true" className="h-2.5 w-2.5 rounded-full bg-success" />{t("calendar.legendConfirmed")}</span>
              <span className="inline-flex items-center gap-1.5"><span aria-hidden="true" className="h-2.5 w-2.5 rounded-full bg-brand" />{t("calendar.legendCheckedIn")}</span>
              <span className="inline-flex items-center gap-1.5"><span aria-hidden="true" className="h-2.5 w-2.5 rounded-full border border-line bg-surface" />{t("calendar.legendAvailable")}</span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[860px] border-collapse table-fixed">
              <caption className="sr-only">{monthLabel}</caption>
              <thead>
                <tr className="border-b border-line bg-surface">
                  {WEEKDAYS.map((weekday) => (
                    <th key={weekday} scope="col" className="px-3 py-3 text-left text-[11px] font-semibold uppercase tracking-[0.08em] text-muted">
                      {weekday}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {Array.from({ length: 6 }, (_, weekIndex) => {
                  const week = days.slice(weekIndex * 7, weekIndex * 7 + 7);
                  return (
                    <tr key={weekIndex} className="align-top">
                      {week.map((day) => {
                        const iso = isoDate(day);
                        const covering = reservations.filter((row) => row.check_in_date <= iso && iso < row.check_out_date);
                        const arrivalsCount = reservations.filter((row) => row.check_in_date === iso).length;
                        const departuresCount = reservations.filter((row) => row.check_out_date === iso).length;
                        const shown = covering.slice(0, MAX_CHIPS);
                        const extra = covering.length - shown.length;
                        const isToday = iso === today;
                        const isSelected = iso === selectedIso;
                        const isOtherMonth = day.getMonth() !== cursor.getMonth();
                        const isWeekend = day.getDay() === 0 || day.getDay() === 6;
                        return (
                          <td
                            key={iso}
                            className={cn(
                              "h-[132px] border-b border-r border-line/70 p-2 align-top transition-colors last:border-r-0",
                              isOtherMonth && "bg-canvas/30",
                              isWeekend && !isOtherMonth && "bg-canvas/20",
                              isSelected && "bg-brand-soft/20",
                            )}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <button
                                type="button"
                                onClick={() => { setSelectedIso(iso); setDayViewOpen(true); }}
                                aria-label={`Open ${iso}`}
                                aria-pressed={isSelected}
                                className={cn(
                                  "inline-flex h-9 w-9 items-center justify-center rounded-full text-sm font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
                                  isToday ? "bg-brand text-white shadow-sm" : "text-ink hover:bg-canvas",
                                  isOtherMonth && !isToday && "text-muted",
                                )}
                              >
                                {day.getDate()}
                              </button>
                              <div className="flex items-center gap-1">
                                {arrivalsCount > 0 && <span className="rounded-full bg-success/10 px-1.5 py-0.5 text-[10px] font-semibold text-success" title="Arrivals">+{arrivalsCount}</span>}
                                {departuresCount > 0 && <span className="rounded-full bg-accent-soft px-1.5 py-0.5 text-[10px] font-semibold text-warning" title="Departures">-{departuresCount}</span>}
                                {covering.length > 0 && (
                                  <span className="rounded-full bg-canvas px-2 py-0.5 text-[10px] font-semibold text-muted ring-1 ring-inset ring-line">
                                    {covering.length}
                                  </span>
                                )}
                              </div>
                            </div>

                            <div className="mt-2 grid gap-1">
                              {shown.map((row) => (
                                <button
                                  key={row.id}
                                  type="button"
                                  onClick={() => { setSelectedIso(iso); setDayViewOpen(true); }}
                                  className={cn(
                                    "flex w-full items-center gap-1.5 rounded-md border px-1.5 py-1 text-left text-[11px] leading-tight hover:brightness-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40",
                                    statusChipClass(row.status_code),
                                  )}
                                  title={`${guestLabel(row)} · ${row.code}`}
                                >
                                  <span aria-hidden="true" className={cn("h-1.5 w-1.5 shrink-0 rounded-full", statusDot(row.status_code))} />
                                  <span className="min-w-0 flex-1 truncate">
                                    <span className="truncate font-medium">{guestLabel(row)}</span>
                                    <span className="ml-1 text-[10px] opacity-70">{row.code}</span>
                                  </span>
                                </button>
                              ))}
                              {extra > 0 && (
                                <button
                                  type="button"
                                  onClick={() => { setSelectedIso(iso); setDayViewOpen(true); }}
                                  className="px-1 text-left text-[11px] font-medium text-muted hover:text-ink"
                                >
                                  +{extra} more
                                </button>
                              )}
                            </div>
                          </td>
                        );
                      })}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="grid gap-4">
          <Section title={t("calendar.selectedDay")}>
            <div className="rounded-card border border-line bg-surface p-4 shadow-card">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-ink">
                    {selectedDate.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric", year: "numeric" })}
                  </p>
                  <p className="mt-1 text-xs text-muted">{selectedReservations.length} in-house · {selectedArrivals.length} arrival{selectedArrivals.length === 1 ? "" : "s"} · {selectedDepartures.length} departure{selectedDepartures.length === 1 ? "" : "s"}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button variant="secondary" onClick={() => { const d = new Date(selectedIso+"T00:00:00"); d.setDate(d.getDate()+1); const out=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`; window.location.hash = `reservations?new=1&check_in=${selectedIso}&check_out=${out}`; }}>New booking</Button>
                  <Button variant="secondary" onClick={() => setDayViewOpen(true)}>
                    <Clock3 size={14} aria-hidden="true" />
                    Day timeline
                  </Button>
                </div>
              </div>

              <div className="mt-4 grid gap-2">
                {selectedReservations.length === 0 ? (
                  <p className="rounded-control border border-dashed border-line bg-canvas/30 px-3 py-6 text-center text-sm text-muted">
                    {t("calendar.selectedEmpty")}
                  </p>
                ) : (
                  selectedReservations.slice(0, 6).map((row) => (
                    <button
                      key={row.id}
                      type="button"
                      onClick={() => setDayViewOpen(true)}
                      className="rounded-card border border-line bg-canvas/30 p-3 text-left transition hover:border-brand/30 hover:bg-brand-soft/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate text-sm font-medium text-ink">{row.guest_name || row.code}</span>
                        <span className={cn("h-2 w-2 shrink-0 rounded-full", statusDot(row.status_code))} aria-hidden="true" />
                      </div>
                      <p className="mt-1 text-xs text-muted">{row.code} · {row.check_in_date} → {row.check_out_date}</p>
                      <p className="mt-1 inline-flex items-center gap-1 text-xs text-muted">
                        <Users size={12} aria-hidden="true" />
                        {(row.adults ?? 1)} adult{(row.adults ?? 1) === 1 ? "" : "s"}{(row.children ?? 0) > 0 ? `, ${row.children} child${row.children === 1 ? "" : "ren"}` : ""}
                      </p>
                    </button>
                  ))
                )}
                {selectedReservations.length > 6 && (
                  <p className="text-xs text-muted">+{selectedReservations.length - 6} more in day timeline</p>
                )}
              </div>
            </div>
          </Section>

          <div className="rounded-card border border-line bg-surface p-4 shadow-card">
            <p className="text-sm font-semibold text-ink">Legend</p>
            <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-muted">
              <span className="inline-flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-success" />Confirmed</span>
              <span className="inline-flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-brand" />Checked in</span>
              <span className="inline-flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-accent" />Tentative</span>
              <span className="inline-flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-warning" />No show</span>
              <span className="inline-flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-danger" />Cancelled</span>
              <span className="inline-flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-muted" />Checked out</span>
            </div>
          </div>
        </div>
      </div>

      <DayView
        open={dayViewOpen}
        onClose={() => setDayViewOpen(false)}
        date={selectedIso}
        token={token}
      />
    </div>
  );
}
