import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { listReservations } from "../api";
import { Button } from "../components/ui/button";
import { DayView } from "../components/ui/day-view";
import { PageHeader, Section } from "../components/layout/page";
import { cn } from "../lib/utils";
import { isoDate, todayIso } from "../lib/dates";
import { t } from "../i18n/messages";

interface Props {
  token: string;
  onNavigate?: (id: string) => void;
}

const WEEKDAYS = t("calendar.weekdays").split(", ");
const MAX_CHIPS = 2;

function monthGrid(month: Date): Date[] {
  const first = new Date(month.getFullYear(), month.getMonth(), 1);
  const offset = (first.getDay() + 6) % 7; // Monday-first week start
  const start = new Date(first);
  start.setDate(first.getDate() - offset);
  const days: Date[] = [];
  for (let index = 0; index < 42; index += 1) {
    const date = new Date(start);
    date.setDate(start.getDate() + index);
    days.push(date);
  }
  return days;
}

function chunk<T>(items: T[], size: number): T[][] {
  const groups: T[][] = [];
  for (let index = 0; index < items.length; index += size) {
    groups.push(items.slice(index, index + size));
  }
  return groups;
}

function shiftMonth(month: Date, delta: number): Date {
  return new Date(month.getFullYear(), month.getMonth() + delta, 1);
}

export function Calendar({ token, onNavigate }: Props) {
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

  return (
    <div className="grid gap-4">
      <PageHeader
        title={t("calendar.title")}
        subtitle={t("calendar.subtitle")}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              aria-label={t("calendar.previousMonth")}
              onClick={() => setCursor((current) => shiftMonth(current, -1))}
            >
              <ChevronLeft size={16} aria-hidden="true" />
            </Button>
            <Button variant="secondary" onClick={() => setCursor(new Date())}>
              {t("ui.today")}
            </Button>
            <Button
              variant="secondary"
              aria-label={t("calendar.nextMonth")}
              onClick={() => setCursor((current) => shiftMonth(current, 1))}
            >
              <ChevronRight size={16} aria-hidden="true" />
            </Button>
          </div>
        }
      />
      <div className="flex flex-wrap items-center gap-4 text-xs text-muted">
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true" className="h-2.5 w-2.5 rounded-full bg-brand-soft ring-1 ring-brand/40" />
          {t("calendar.legendOccupied")}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true" className="h-2.5 w-2.5 rounded-full border border-line bg-surface" />
          {t("calendar.legendAvailable")}
        </span>
      </div>
      <div className="overflow-x-auto rounded-card border border-line bg-surface shadow-card">
        <div className="px-3 pt-3 text-sm font-medium text-ink">{cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</div>
        <table className="w-full border-collapse text-sm">
          <caption className="sr-only">{cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</caption>
          <thead>
            <tr className="border-b border-line">
              {WEEKDAYS.map((weekday) => (
                <th
                  key={weekday}
                  scope="col"
                  className="px-2 py-2.5 text-left text-xs font-semibold uppercase tracking-wide text-muted"
                >
                  {weekday}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {chunk(days, 7).map((week, weekIndex) => (
              <tr key={weekIndex}>
                {week.map((day) => {
                  const iso = isoDate(day);
                  const covering = reservations.filter((row) => row.check_in_date <= iso && iso < row.check_out_date);
                  const shown = covering.slice(0, MAX_CHIPS);
                  const extra = covering.length - shown.length;
                  const isToday = iso === today;
                  const isOtherMonth = day.getMonth() !== cursor.getMonth();
                  return (
                    <td
                      key={iso}
                      className={cn(
                        "min-h-11 border border-line/60 p-1.5 align-top",
                        isOtherMonth && "bg-surface/50 text-muted",
                        isToday && "ring-1 ring-brand/40",
                      )}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <button
                          type="button"
                          onClick={() => { setSelectedIso(iso); setDayViewOpen(true); }}
                          aria-label={`${day.getDate()} ${cursor.toLocaleDateString(undefined, { month: "long" })}`}
                          className="min-h-11 min-w-11 rounded-control text-sm font-medium text-ink transition-colors hover:bg-brand-soft/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                        >
                          {day.getDate()}
                        </button>
                        {shown.map((row) => (
                          <span
                            key={row.id}
                            className="inline-flex min-h-6 items-center rounded-full bg-brand-soft px-1.5 text-[11px] font-semibold text-brand-strong"
                          >
                            {row.code}
                          </span>
                        ))}
                        {extra > 0 && <span className="text-[11px] font-medium text-muted">+{extra}</span>}
                      </div>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Section title={t("calendar.selectedDay")}>
        {selectedReservations.length === 0 ? (
          <p className="text-sm text-muted">{t("calendar.selectedEmpty")}</p>
        ) : (
          <ul className="grid gap-2">
            {selectedReservations.map((row) => (
              <li key={row.id} className="rounded-card border border-line bg-canvas/40 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium text-ink">{row.code}</span>
                  <span className="text-xs text-muted">
                    {row.check_in_date} → {row.check_out_date}
                  </span>
                </div>
                <p className="mt-1 text-sm text-muted">
                  {row.guest_name || "—"} · {row.adults ?? 1} adult{(row.adults ?? 1) === 1 ? "" : "s"}
                  {(row.children ?? 0) > 0 ? `, ${row.children} child${row.children === 1 ? "" : "ren"}` : ""}
                </p>
                <p className="text-xs text-muted">{row.total_amount ? `Total ${row.total_amount}` : ""}</p>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <DayView
        open={dayViewOpen}
        onClose={() => setDayViewOpen(false)}
        date={selectedIso}
        token={token}
        onNavigate={onNavigate}
      />
    </div>
  );
}
