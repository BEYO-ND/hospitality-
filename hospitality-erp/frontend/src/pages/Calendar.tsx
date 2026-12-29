import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { listReservations } from "../api";
import { Button } from "../components/ui/button";
import { PageHeader } from "../components/layout/page";
import { cn } from "../lib/utils";
import { isoDate } from "../lib/dates";
import { t } from "../i18n/messages";

interface Props {
  token: string;
}

const WEEKDAYS = t("calendar.weekdays").split(", ");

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

export function Calendar({ token }: Props) {
  const [cursor, setCursor] = useState(() => new Date());
  const reservationsQuery = useQuery({
    queryKey: ["calendar-reservations"],
    queryFn: () => listReservations(token),
  });
  const reservations = reservationsQuery.data ?? [];
  const days = useMemo(() => monthGrid(cursor), [cursor]);
  const today = isoDate();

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
      <div className="overflow-x-auto rounded-card border border-line bg-surface shadow-card">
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
                  const count = reservations.filter((row) => row.check_in_date <= iso && iso < row.check_out_date).length;
                  const isToday = iso === today;
                  const isOtherMonth = day.getMonth() !== cursor.getMonth();
                  return (
                    <td
                      key={iso}
                      title={count > 0 ? t("calendar.booked", { count }) : undefined}
                      className={cn(
                        "min-h-11 border border-line/60 p-1.5 align-top",
                        isOtherMonth && "bg-surface/50 text-muted",
                        isToday && "ring-1 ring-brand/40",
                      )}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className={cn("text-sm font-medium", isToday ? "text-brand-strong" : "text-ink")}>{day.getDate()}</span>
                        {count > 0 && (
                          <span className="inline-flex min-h-6 items-center rounded-full bg-brand-soft px-1.5 text-[11px] font-semibold text-brand-strong">
                            {count}
                          </span>
                        )}
                      </div>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
