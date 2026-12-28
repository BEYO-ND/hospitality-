import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BedDouble, LogIn, LogOut, Percent, Rocket, Settings2, TrendingUp, Users, Wallet } from "lucide-react";
import { useMemo } from "react";
import {
  getOccupancyReport,
  getRevenueReport,
  listAccommodationUnits,
  listProperties,
  listReservations,
  reservationAction,
  requestIdOf,
  type Reservation,
} from "../api";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { PageHeader, Section } from "../components/layout/page";
import { StatusBadge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Checkbox } from "../components/ui/checkbox";
import { CountUp } from "../components/ui/count-up";
import { Skeleton } from "../components/ui/skeleton";
import { StatCard } from "../components/ui/stat-card";
import { toast } from "../components/ui/toast";
import { formatDate, formatMoney, formatPercent } from "../lib/format";
import { addDaysIso, todayIso } from "../lib/dates";
import { t } from "../i18n/messages";
import { cn } from "../lib/utils";
import { useHomeWidgets, type HomeWidgetId } from "../store/home-widgets";

interface Props {
  token: string;
  onNavigate?: (id: string) => void;
  /** Quick actions are hidden unless the role has the matching permission. */
  canCheckIn?: boolean;
  canCheckOut?: boolean;
}

const HOME_WIDGETS: { id: HomeWidgetId; label: string }[] = [
  { id: "glance", label: t("home.widgetGlance") },
  { id: "kpis", label: t("home.widgetKpis") },
  { id: "board", label: t("home.widgetBoard") },
  { id: "charts", label: t("home.widgetCharts") },
];

const today = todayIso();
const daysAgo = (days: number) => addDaysIso(-days);
const lastNDays = (n: number) => Array.from({ length: n }, (_, index) => daysAgo(n - 1 - index));

function sum(values: number[]): number {
  return values.reduce((total, value) => total + value, 0);
}

export function Home({ token, onNavigate, canCheckIn = false, canCheckOut = false }: Props) {
  const queryClient = useQueryClient();
  const widgetVisible = useHomeWidgets((state) => state.visible);
  const toggleWidget = useHomeWidgets((state) => state.toggle);

  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const units = useQuery({ queryKey: ["accommodation-units"], queryFn: () => listAccommodationUnits(token) });
  const reservations = useQuery({ queryKey: ["home-reservations"], queryFn: () => listReservations(token) });
  const occupancy = useQuery({
    queryKey: ["report", "occupancy", "home"],
    queryFn: () => getOccupancyReport(token, daysAgo(13), today),
  });
  const revenue = useQuery({
    queryKey: ["report", "revenue", "home"],
    queryFn: () => getRevenueReport(token, daysAgo(29), today),
  });

  const occupancyRows = occupancy.data ?? [];
  const revenueRows = revenue.data ?? [];
  const allReservations = reservations.data ?? [];
  const unitCount = units.data?.length ?? 0;
  const totalUnits = Math.max(unitCount, 1);

  /* ------------------------------ KPIs ------------------------------ */

  const week = lastNDays(7);
  const roomsByDate = new Map<string, number>();
  for (const row of occupancyRows) {
    roomsByDate.set(row.stay_date, (roomsByDate.get(row.stay_date) ?? 0) + row.rooms_occupied);
  }
  const roomsSeries = week.map((date) => roomsByDate.get(date) ?? 0);
  const occupiedToday = roomsSeries[roomsSeries.length - 1] ?? 0;
  // Without known rooms the percentage would be meaningless: show the count instead.
  const occupancyPct = unitCount > 0 ? Math.min(100, Math.round((occupiedToday / totalUnits) * 100)) : null;
  const occupancySeries = roomsSeries.map((rooms) =>
    unitCount > 0 ? Math.min(100, Math.round((rooms / totalUnits) * 100)) : 0,
  );
  const roomNights = sum(roomsSeries);

  const revenueByDate = new Map<string, number>();
  for (const row of revenueRows) {
    revenueByDate.set(row.business_date, (revenueByDate.get(row.business_date) ?? 0) + Number(row.amount));
  }
  const revenueSeries = week.map((date) => revenueByDate.get(date) ?? 0);
  const revenueWeek = sum(revenueSeries);
  const adr = roomNights > 0 ? revenueWeek / roomNights : 0;
  const revpar = revenueWeek / (totalUnits * 7);

  // Week-over-week deltas (the reports cover enough history to compare).
  const previousWeek = lastNDays(14).slice(0, 7);
  const previousRooms = sum(previousWeek.map((date) => roomsByDate.get(date) ?? 0));
  const previousRevenue = sum(previousWeek.map((date) => revenueByDate.get(date) ?? 0));
  const occupancyChange = previousRooms > 0 ? ((roomNights - previousRooms) / previousRooms) * 100 : undefined;
  const revenueChange = previousRevenue > 0 ? ((revenueWeek - previousRevenue) / previousRevenue) * 100 : undefined;
  const previousAdr = previousRooms > 0 ? previousRevenue / previousRooms : 0;
  const adrChange = previousAdr > 0 ? ((adr - previousAdr) / previousAdr) * 100 : undefined;

  const inHouse = allReservations.filter((row) => row.status_code === "checked_in");
  const arrivals = allReservations.filter(
    (row) => row.check_in_date === today && ["tentative", "confirmed"].includes(row.status_code),
  );
  const departures = inHouse.filter((row) => row.check_out_date === today);
  const noData =
    !properties.isLoading &&
    !units.isLoading &&
    !reservations.isLoading &&
    !properties.error &&
    !units.error &&
    !reservations.error &&
    (properties.data ?? []).length === 0 &&
    (units.data ?? []).length === 0 &&
    allReservations.length === 0;

  const kpiLoading = occupancy.isLoading || revenue.isLoading || units.isLoading || reservations.isLoading;

  /* -------------------------- Revenue mix --------------------------- */

  const revenueMix = useMemo(() => {
    const byType = new Map<string, number>();
    for (const row of revenue.data ?? []) {
      byType.set(row.line_type, (byType.get(row.line_type) ?? 0) + Number(row.amount));
    }
    const sorted = [...byType.entries()].sort((a, b) => b[1] - a[1]);
    const top = sorted.slice(0, 4);
    const rest = sorted.slice(4);
    if (rest.length > 0) {
      top.push(["other", sum(rest.map(([, value]) => value))]);
    }
    return top;
  }, [revenue.data]);
  const mixTotal = sum(revenueMix.map(([, value]) => value));
  const chartColors = [1, 2, 3, 4, 5].map((series) => `rgb(var(--color-chart-${series}))`);
  const mixSegments = (() => {
    let offset = 0;
    return revenueMix.map(([label, value], index) => {
      const fraction = mixTotal > 0 ? value / mixTotal : 0;
      const segment = { label, value, fraction, offset, color: chartColors[index % chartColors.length] };
      offset += fraction;
      return segment;
    });
  })();
  const DONUT_CIRCUMFERENCE = 2 * Math.PI * 40;

  /* ---------------------------- Heatmap ----------------------------- */

  const heatDates = lastNDays(14);
  const heatMonth = new Intl.DateTimeFormat(undefined, { month: "short" });
  const heatCells = new Map<string, number>();
  for (const row of occupancyRows) {
    const key = `${row.property_id}:${row.stay_date}`;
    heatCells.set(key, (heatCells.get(key) ?? 0) + row.rooms_occupied);
  }
  const totalHeatRooms = sum([...heatCells.values()]);
  const heatMax = Math.max(1, ...heatCells.values());
  const propertyNames = new Map(
    (properties.data ?? []).map((property) => [
      property.id,
      property.name || property.code || t("home.unknownProperty"),
    ]),
  );
  const heatRows = [...new Set(occupancyRows.map((row) => row.property_id))].map((id) => ({
    id,
    label: propertyNames.get(id) ?? t("home.unknownProperty"),
  }));

  /* --------------------------- Check-in/out -------------------------- */

  const transition = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "check-in" | "check-out" }) =>
      reservationAction(token, id, action),
    onMutate: async ({ id, action }) => {
      await queryClient.cancelQueries({ queryKey: ["home-reservations"] });
      const previous = queryClient.getQueryData<Reservation[]>(["home-reservations"]);
      queryClient.setQueryData<Reservation[]>(["home-reservations"], (rows) =>
        rows?.map((row) =>
          row.id === id ? { ...row, status_code: action === "check-in" ? "checked_in" : "checked_out" } : row,
        ),
      );
      return { previous };
    },
    onSuccess: (_data, variables) => {
      toast(variables.action === "check-in" ? t("home.checkedIn") : t("home.checkedOut"), "success");
    },
    onError: (error: Error, _variables, context) => {
      if (context?.previous) {
        queryClient.setQueryData(["home-reservations"], context.previous);
      }
      toast(error.message, "error");
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["home-reservations"] });
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
      void queryClient.invalidateQueries({ queryKey: ["report", "occupancy"] });
    },
  });

  if (noData) {
    return (
      <div className="grid gap-6">
        <PageHeader
          title={t("home.title")}
          subtitle={t("home.subtitle", { date: formatDate(today) })}
          actions={<WidgetToggles visible={widgetVisible} onToggle={toggleWidget} />}
        />
        <section className="animate-fade-up rounded-card border border-dashed border-line bg-canvas/40 p-6 motion-reduce:animate-none sm:p-10">
          <span className="grid h-12 w-12 place-items-center rounded-2xl bg-brand-soft text-brand-strong">
            <Rocket size={22} aria-hidden="true" />
          </span>
          <h2 className="type-title mt-4 text-ink">{t("home.welcomeTitle")}</h2>
          <p className="mt-1 max-w-md text-sm text-muted">
            {t("home.welcomeDesc")}
          </p>
          <ol className="mt-6 grid max-w-2xl gap-3">
            {[
              {
                title: t("home.stepProperty"),
                description: t("home.stepPropertyDesc"),
                action: "Open properties",
                target: "properties",
              },
              {
                title: t("home.stepReservation"),
                description: t("home.stepReservationDesc"),
                action: t("home.stepReservationAction"),
                target: "reservations",
              },
              {
                title: t("home.stepReports"),
                description: t("home.stepReportsDesc"),
                action: t("home.stepReportsAction"),
                target: "reports",
              },
            ].map((step, index) => (
              <li
                key={step.title}
                className="flex flex-wrap items-center gap-3 rounded-card border border-line bg-surface p-4 shadow-card"
              >
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-brand-soft text-xs font-semibold text-brand-strong">
                  {index + 1}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold text-ink">{step.title}</span>
                  <span className="block text-xs text-muted">{step.description}</span>
                </span>
                {onNavigate && (
                  <Button variant="secondary" onClick={() => onNavigate(step.target)}>
                    {step.action}
                  </Button>
                )}
              </li>
            ))}
          </ol>
        </section>
      </div>
    );
  }

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("home.title")}
        subtitle={t("home.subtitle", { date: formatDate(today) })}
        actions={<WidgetToggles visible={widgetVisible} onToggle={toggleWidget} />}
      />

      {(properties.error || units.error) && (
        <div className="grid gap-2">
          {properties.error && (
            <InlineError error={properties.error} onRetry={() => void properties.refetch()} />
          )}
          {units.error && <InlineError error={units.error} onRetry={() => void units.refetch()} />}
        </div>
      )}
      {!properties.error && !properties.isLoading && (properties.data ?? []).length === 0 && (
        <div className="rounded-card border border-brand/20 bg-brand-soft/30 p-5">
          <p className="type-heading text-ink">Set up your property to get started</p>
          <p className="mt-1 text-sm text-muted">Create a property, rooms, and rates before taking bookings and managing operations.</p>
          <div className="mt-4 flex flex-wrap gap-2">
            {onNavigate && <Button onClick={() => onNavigate("properties")}>Open Properties setup</Button>}
            {onNavigate && <Button variant="secondary" onClick={() => onNavigate("guests")}>Add guests</Button>}
          </div>
        </div>
      )}
      {!units.error && !properties.error && !properties.isLoading && (properties.data ?? []).length > 0 && !units.isLoading && (units.data ?? []).length === 0 && (
        <div className="rounded-card border border-warning/25 bg-warning/5 p-5">
          <p className="type-heading text-ink">Add rooms to start managing bookings</p>
          <p className="mt-1 text-sm text-muted">Your property is set up, but there are no rooms/units yet. Add room categories and units in Properties.</p>
          {onNavigate && <div className="mt-4"><Button variant="secondary" onClick={() => onNavigate("properties")}>Set up rooms</Button></div>}
        </div>
      )}

      {/* Today at a glance */}
      <div className={cn("flex flex-wrap items-center gap-2", !widgetVisible.glance && "hidden")}>
        <GlanceItem icon={LogIn} label={t("home.glanceArrivals")} value={reservations.error ? "—" : arrivals.length} />
        <GlanceItem icon={BedDouble} label={t("home.glanceInHouse")} value={reservations.error ? "—" : inHouse.length} />
        <GlanceItem icon={LogOut} label={t("home.glanceDepartures")} value={reservations.error ? "—" : departures.length} />
        <GlanceItem
          icon={Percent}
          label={t("home.glanceOccupied")}
          value={occupancyPct === null ? "—" : `${occupancyPct}%`}
        />
      </div>

      {/* KPI cards with 7-day trends */}
      <div className={cn("stagger-in grid gap-3 sm:grid-cols-2 xl:grid-cols-4", !widgetVisible.kpis && "hidden")}>
        <StatCard
          label={t("home.occupancyToday")}
          value={
            kpiLoading ? (
              <Skeleton className="h-7 w-20" />
            ) : occupancyPct === null ? (
              "—"
            ) : (
              <CountUp value={occupancyPct} format={(n) => `${Math.round(n)}%`} />
            )
          }
          hint={
            unitCount > 0
              ? t("home.hintRoomsOf", { occupied: occupiedToday, total: totalUnits })
              : t("home.hintRooms", { occupied: occupiedToday })
          }
          icon={Percent}
          trend={occupancySeries}
          change={
            occupancyChange !== undefined ? { value: occupancyChange, period: t("home.changePeriod") } : undefined
          }
          onClick={onNavigate ? () => onNavigate("reports") : undefined}
        />
        <StatCard
          label={t("home.adr")}
          value={
            kpiLoading ? <Skeleton className="h-7 w-24" /> : <CountUp value={adr} format={(n) => formatMoney(n)} />
          }
          hint={t("home.hintAdr")}
          change={adrChange !== undefined ? { value: adrChange } : undefined}
          icon={TrendingUp}
          trend={revenueSeries.map((value, index) => (roomsSeries[index] > 0 ? value / roomsSeries[index] : 0))}
          onClick={onNavigate ? () => onNavigate("reports") : undefined}
        />
        <StatCard
          label={t("home.revpar")}
          value={
            kpiLoading ? <Skeleton className="h-7 w-24" /> : <CountUp value={revpar} format={(n) => formatMoney(n)} />
          }
          hint={t("home.hintRevpar")}
          icon={Wallet}
          tone="accent"
          trend={revenueSeries}
          change={revenueChange !== undefined ? { value: revenueChange } : undefined}
          onClick={onNavigate ? () => onNavigate("reports") : undefined}
        />
        <StatCard
          label={t("home.inHouse")}
          value={
            reservations.error ? "—" : kpiLoading ? <Skeleton className="h-7 w-12" /> : <CountUp value={inHouse.length} />
          }
          hint={t("home.hintInHouse")}
          icon={Users}
          onClick={onNavigate ? () => onNavigate("frontdesk") : undefined}
        />
      </div>

      {/* Arrivals / in-house / departures board */}
      <Section
        title={t("home.board")}
        className={!widgetVisible.board ? "hidden" : undefined}
        actions={
          <div className="flex items-center gap-2">
            {!reservations.error && (
              <span className="type-caption">
                {arrivals.length + inHouse.length + departures.length === 1
                  ? t("home.movementOne")
                  : t("home.movements", { count: arrivals.length + inHouse.length + departures.length })}
              </span>
            )}
            {onNavigate && <Button variant="ghost" className="min-h-10 px-3 text-xs" onClick={() => onNavigate("reservations")}>{t("home.viewReservations")}</Button>}
          </div>
        }
      >
        {reservations.error ? (
          <ErrorState
            message={reservations.error.message}
            onRetry={() => void reservations.refetch()}
            requestId={requestIdOf(reservations.error)}
          />
        ) : (
          <div className="stagger-in grid gap-3 lg:grid-cols-3">
            <BoardColumn
              title={t("home.glanceArrivals")}
              icon={LogIn}
              iconClass="text-brand-strong"
              count={arrivals.length}
              loading={reservations.isLoading}
              rows={arrivals}
              action={
                canCheckIn
                  ? (row) => (
                      <Button
                        variant="secondary"
                        className="min-h-10 px-3 text-xs"
                        aria-label={t("home.checkInRow", { code: row.code })}
                        disabled={transition.isPending}
                        onClick={() => transition.mutate({ id: row.id, action: "check-in" })}
                      >
                        {t("home.checkIn")}
                      </Button>
                    )
                  : undefined
              }
            />
            <BoardColumn
              title={t("home.glanceInHouse")}
              icon={BedDouble}
              iconClass="text-warning"
              count={inHouse.length}
              loading={reservations.isLoading}
              rows={inHouse}
            />
            <BoardColumn
              title={t("home.glanceDepartures")}
              icon={LogOut}
              iconClass="text-danger"
              count={departures.length}
              loading={reservations.isLoading}
              rows={departures}
              action={
                canCheckOut
                  ? (row) => (
                      <Button
                        variant="secondary"
                        className="min-h-10 px-3 text-xs"
                        aria-label={t("home.checkOutRow", { code: row.code })}
                        disabled={transition.isPending}
                        onClick={() => transition.mutate({ id: row.id, action: "check-out" })}
                      >
                        {t("home.checkOut")}
                      </Button>
                    )
                  : undefined
              }
            />
          </div>
        )}
      </Section>

      <div className={cn("grid gap-4 lg:grid-cols-[1.4fr_1fr]", !widgetVisible.charts && "hidden")}>
        {/* Occupancy heatmap */}
        <section className="rounded-card border border-line bg-surface p-4 shadow-card">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="type-heading text-ink">{t("home.heatmap")}</h2>
            <span className="type-caption">{t("home.last14")}</span>
          </div>
          {occupancy.error ? (
            <ErrorState
              message={occupancy.error.message}
              onRetry={() => void occupancy.refetch()}
              requestId={requestIdOf(occupancy.error)}
            />
          ) : occupancy.isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : heatRows.length === 0 ? (
            <EmptyState title={t("home.noOccupancy")} description={t("home.noOccupancyDesc")} />
          ) : (
            <>
              <div
                className="overflow-x-auto focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                role="region"
                aria-label={`${t("home.heatmapCaption")} · ${totalHeatRooms} rooms`}
              >
                <table className="w-full border-separate border-spacing-1">
                  <caption className="sr-only">{t("home.heatmapCaption")}</caption>
                  <thead>
                    <tr>
                      <th scope="col" className="sr-only">
                        Property
                      </th>
                      {heatDates.map((date, index) => {
                        const showMonth = index === 0 || date.slice(0, 7) !== heatDates[index - 1].slice(0, 7);
                        return (
                          <th
                            key={date}
                            scope="col"
                            className="whitespace-nowrap px-0 py-0 text-center text-xs font-medium text-muted"
                            title={date}
                          >
                            <span className="block leading-tight">{date.slice(8)}</span>
                            <span className="block text-xs font-normal leading-tight" aria-hidden="true">
                              {showMonth ? heatMonth.format(new Date(`${date}T00:00:00`)) : "\u00A0"}
                            </span>
                          </th>
                        );
                      })}
                    </tr>
                  </thead>
                  <tbody>
                    {heatRows.map((row) => (
                      <tr key={row.id}>
                        <th scope="row" className="pr-2 text-left text-xs font-medium text-ink">
                          {row.label}
                        </th>
                        {heatDates.map((date) => {
                          const value = heatCells.get(`${row.id}:${date}`) ?? 0;
                          const alpha = value === 0 ? 0 : 0.15 + 0.75 * (value / heatMax);
                          return (
                            <td
                              key={date}
                              className="p-0"
                              title={t("home.cellTitle", { property: row.label, date, rooms: value })}
                            >
                              <div
                                className="h-6 w-full rounded-[4px] border border-line/50 transition-transform duration-150 hover:scale-110"
                                style={{ backgroundColor: `rgb(var(--color-brand) / ${alpha})` }}
                              />
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mt-2 flex items-center justify-end gap-2 text-xs text-muted">
                {t("home.fewer")}
                <span className="flex gap-0.5">
                  {[0.15, 0.35, 0.55, 0.75, 0.9].map((alpha) => (
                    <span
                      key={alpha}
                      className="h-3 w-4 rounded-[3px]"
                      style={{ backgroundColor: `rgb(var(--color-brand) / ${alpha})` }}
                    />
                  ))}
                </span>
                {t("home.more")}
              </div>
            </>
          )}
        </section>

        {/* Revenue mix donut */}
        <section className="rounded-card border border-line bg-surface p-4 shadow-card">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="type-heading text-ink">{t("home.revenueMix")}</h2>
            <span className="type-caption">{t("home.last30")}</span>
          </div>
          {revenue.error ? (
            <ErrorState
              message={revenue.error.message}
              onRetry={() => void revenue.refetch()}
              requestId={requestIdOf(revenue.error)}
            />
          ) : revenue.isLoading ? (
            <Skeleton className="h-32 w-full" />
          ) : mixSegments.length === 0 ? (
            <EmptyState title={t("home.noRevenue")} description={t("home.noRevenueDesc")} />
          ) : (
            <div className="flex flex-wrap items-center gap-5">
              <div className="relative">
                <svg
                  viewBox="0 0 100 100"
                  className="h-36 w-36 -rotate-90"
                  role="img"
                  aria-label={t("home.donutLabel")}
                >
                  <circle cx="50" cy="50" r="40" fill="none" stroke="rgb(var(--color-line))" strokeWidth="12" />
                  {mixSegments.map((segment) => (
                    <circle
                      key={segment.label}
                      cx="50"
                      cy="50"
                      r="40"
                      fill="none"
                      stroke={segment.color}
                      strokeWidth="12"
                      strokeDasharray={`${segment.fraction * DONUT_CIRCUMFERENCE} ${DONUT_CIRCUMFERENCE}`}
                      strokeDashoffset={-segment.offset * DONUT_CIRCUMFERENCE}
                      tabIndex={0}
                      role="img"
                      aria-label={`${segment.label.replaceAll("_", " ")}: ${formatMoney(segment.value)}`}
                      className="outline-none transition-[stroke-width] duration-150 hover:stroke-[14] focus-visible:stroke-[14]"
                    >
                      <title>{`${segment.label.replaceAll("_", " ")}: ${formatMoney(segment.value)}`}</title>
                    </circle>
                  ))}
                </svg>
                <div className="absolute inset-0 grid place-items-center text-center">
                  <div>
                    <p className="type-caption uppercase">{t("home.total")}</p>
                    <p className="font-display text-sm font-semibold text-ink">{formatMoney(mixTotal)}</p>
                  </div>
                </div>
              </div>
              <ul className="min-w-0 flex-1 grid gap-1.5 text-sm">
                {mixSegments.map((segment) => (
                  <li key={segment.label} className="flex items-center gap-2">
                    <span
                      aria-hidden="true"
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: segment.color }}
                    />
                    <span className="truncate text-ink">{segment.label.replaceAll("_", " ")}</span>
                    <span className="ml-auto tabular-nums text-muted">{formatMoney(segment.value)}</span>
                    <span className="w-12 text-right text-xs tabular-nums text-muted">
                      {formatPercent(segment.fraction * 100)}
                    </span>
                  </li>
                ))}
              </ul>
              {/* Accessible fallback for the chart */}
              <table className="sr-only">
                <caption>{t("home.revenueCaption")}</caption>
                <thead>
                  <tr>
                    <th scope="col">{t("reports.lineType")}</th>
                    <th scope="col">{t("reports.amount")}</th>
                    <th scope="col">{t("home.share")}</th>
                  </tr>
                </thead>
                <tbody>
                  {mixSegments.map((segment) => (
                    <tr key={segment.label}>
                      <td>{segment.label}</td>
                      <td>{formatMoney(segment.value)}</td>
                      <td>{formatPercent(segment.fraction * 100)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

function WidgetToggles({
  visible,
  onToggle,
}: {
  visible: Record<HomeWidgetId, boolean>;
  onToggle: (id: HomeWidgetId) => void;
}) {
  return (
    <details className="relative">
      <summary className="flex min-h-10 cursor-pointer list-none items-center gap-1.5 rounded-full border border-line bg-surface px-4 text-xs font-medium text-ink shadow-card transition-colors hover:bg-brand-soft/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand [&::-webkit-details-marker]:hidden">
        <Settings2 size={14} aria-hidden="true" />
        {t("home.customizeWidgets")}
      </summary>
      <div className="absolute right-0 z-20 mt-2 w-56 rounded-card border border-line bg-surface p-3 shadow-overlay">
        <p className="type-caption uppercase">{t("home.widgetsTitle")}</p>
        <ul className="mt-2 grid gap-1">
          {HOME_WIDGETS.map((widget) => (
            <li key={widget.id}>
              <label className="flex cursor-pointer items-center gap-2 rounded-control px-1 py-1.5 text-sm">
                <Checkbox checked={visible[widget.id]} onChange={() => onToggle(widget.id)} />
                <span>{widget.label}</span>
              </label>
            </li>
          ))}
        </ul>
      </div>
    </details>
  );
}

function GlanceItem({ icon: Icon, label, value }: { icon: typeof Percent; label: string; value: React.ReactNode }) {
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1.5 text-xs shadow-card">
      <Icon size={13} aria-hidden="true" className="text-brand-strong" />
      <span className="text-muted">{label}</span>
      <span className="font-semibold tabular-nums text-ink">{value}</span>
    </span>
  );
}

interface BoardColumnProps {
  title: string;
  icon: typeof LogIn;
  iconClass: string;
  count: number;
  loading: boolean;
  rows: Reservation[];
  action?: (row: Reservation) => React.ReactNode;
}

function BoardColumn({ title, icon: Icon, iconClass, count, loading, rows, action }: BoardColumnProps) {
  return (
    <div className="rounded-card border border-line bg-surface p-4">
      <div className="mb-3 flex items-center justify-between">
        <p className="flex items-center gap-2 text-sm font-semibold text-ink">
          <Icon size={16} aria-hidden="true" className={iconClass} />
          {title}
        </p>
        <span className="rounded-full bg-canvas px-2 py-0.5 text-xs font-medium text-muted tabular-nums">{count}</span>
      </div>
      {loading ? (
        <div className="grid gap-2">
          <Skeleton className="h-12" />
          <Skeleton className="h-12" />
        </div>
      ) : rows.length === 0 ? (
        <p className="py-6 text-center text-sm text-muted">{t("home.nothingToday")}</p>
      ) : (
        <ul className="grid max-h-64 gap-2 overflow-y-auto pr-0.5">
          {rows.map((row) => (
            <li
              key={row.id}
              className="flex items-center justify-between gap-2 rounded-control border border-line/70 px-2.5 py-2 text-sm transition-colors hover:border-brand/30"
            >
              <div className="min-w-0">
                <p className="flex items-center gap-2 font-mono text-xs font-medium text-ink">
                  {row.code}
                  <StatusBadge status={row.status_code} />
                </p>
                <p className="mt-0.5 text-xs text-muted">
                  {formatDate(row.check_in_date)} → {formatDate(row.check_out_date)}
                </p>
              </div>
              {action?.(row)}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
