import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarClock, ChevronLeft, ChevronRight, Clock, Search, X } from "lucide-react";
import { getReservationHistory, listAccommodationCategories, listAccommodationUnits, listFolios, listReservations, reservationAction, updateReservation, type Reservation } from "../../api";
import { toast } from "./toast";
import { ConfirmDialog } from "./confirm-dialog";
import { StatusBadge } from "./badge";
import { Button } from "./button";
import { Input } from "./input";
import { Modal } from "./modal";
import { Select } from "./select";
import { StatCard } from "./stat-card";
import { cn } from "../../lib/utils";
import { isoDate, todayIso } from "../../lib/dates";
import { t } from "../../i18n/messages";

interface Props {
  open: boolean;
  onClose: () => void;
  /** ISO date (YYYY-MM-DD) of the day being viewed. */
  date: string;
  token: string;
}

const HOURS = Array.from({ length: 24 }, (_, h) => h);
const STATUS_OPTIONS = ["all", "confirmed", "checked_in", "checked_out", "cancelled", "no_show", "tentative"] as const;

function parseIsoDate(iso: string): Date {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, (month || 1) - 1, day || 1);
}

function nightsBetween(startIso: string, endIso: string): number {
  const ms = new Date(endIso).getTime() - new Date(startIso).getTime();
  return Math.max(0, Math.round(ms / 86_400_000));
}

function guestCount(row: Reservation): number {
  return (row.adults ?? 1) + (row.children ?? 0);
}

function clamp(n: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, n));
}

function blockRange(row: Reservation, dayIso: string): { startMin: number; endMin: number; continuesBefore: boolean; continuesAfter: boolean } {
  const continuesBefore = row.check_in_date < dayIso;
  const continuesAfter = row.check_out_date > addDaysIsoLocal(dayIso, 1);
  // Default hotel times when only dates are known.
  const startMin = continuesBefore ? 0 : 14 * 60;
  const endMin = continuesAfter ? 24 * 60 : 11 * 60;
  // Handle same-day edge cases safely.
  const s = clamp(startMin, 0, 24 * 60);
  const e = clamp(endMin, 0, 24 * 60);
  return { startMin: s, endMin: Math.max(e, s + 30), continuesBefore, continuesAfter };
}

function addDaysIsoLocal(iso: string, days: number): string {
  const d = parseIsoDate(iso);
  d.setDate(d.getDate() + days);
  return isoDate(d);
}

function fmtHour(minute: number): string {
  const h = Math.floor(minute / 60) % 24;
  const m = minute % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

function statusTone(status: string): string {
  switch (status) {
    case "confirmed":
      return "border-success/40 bg-success/10 text-ink";
    case "checked_in":
      return "border-brand/40 bg-brand-soft/70 text-ink";
    case "checked_out":
      return "border-line bg-canvas text-muted";
    case "cancelled":
      return "border-danger/30 bg-danger/10 text-danger";
    case "no_show":
      return "border-warning/40 bg-warning/10 text-ink";
    case "tentative":
      return "border-accent/40 bg-accent-soft/70 text-ink";
    default:
      return "border-line bg-surface text-ink";
  }
}

export function DayView({ open, onClose, date, token }: Props) {
  const [dayIso, setDayIso] = useState(date);
  const [statusFilter, setStatusFilter] = useState<(typeof STATUS_OPTIONS)[number]>("all");
  const [roomFilter, setRoomFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<Reservation | null>(null);
  const [now, setNow] = useState(() => new Date());
  const [confirmAction, setConfirmAction] = useState<{ row: Reservation; action: "cancel" | "no-show" } | null>(null);
  const [pendingMove, setPendingMove] = useState<{ row: Reservation; unitId: string | null; unitLabel: string } | null>(null);
  const qc = useQueryClient();
  const actionMutation = useMutation({
    mutationFn: (payload: { id: string; action: "check-in" | "check-out" | "confirm" | "cancel" | "no-show" }) =>
      reservationAction(token, payload.id, payload.action),
    onSuccess: () => {
      toast("Reservation updated", "success");
      void qc.invalidateQueries({ queryKey: ["day-view-reservations"] });
      void qc.invalidateQueries({ queryKey: ["reservations"] });
      setSelected(null);
    },
    onError: (e: Error) => toast(e.message, "error"),
  });
  const moveMutation = useMutation({
    mutationFn: (payload: { row: Reservation; unitId: string | null }) =>
      updateReservation(token, payload.row.id, { accommodation_unit_id: payload.unitId, version: payload.row.version }),
    onSuccess: () => {
      toast("Room updated", "success");
      void qc.invalidateQueries({ queryKey: ["day-view-reservations"] });
      void qc.invalidateQueries({ queryKey: ["reservations"] });
      setPendingMove(null);
    },
    onError: (e: Error) => {
      toast(e.message, "error");
      setPendingMove(null);
    },
  });

  useEffect(() => {
    if (open) setDayIso(date);
  }, [date, open]);

  useEffect(() => {
    if (!open) return;
    const id = window.setInterval(() => setNow(new Date()), 30_000);
    return () => window.clearInterval(id);
  }, [open]);

  const reservationsQuery = useQuery({
    queryKey: ["day-view-reservations"],
    queryFn: () => listReservations(token),
    enabled: open,
  });
  const unitsQuery = useQuery({
    queryKey: ["day-view-units"],
    queryFn: () => listAccommodationUnits(token),
    enabled: open,
  });
  const categoriesQuery = useQuery({
    queryKey: ["day-view-categories"],
    queryFn: () => listAccommodationCategories(token),
    enabled: open,
  });
  const foliosQuery = useQuery({
    queryKey: ["day-view-folios"],
    queryFn: () => listFolios(token),
    enabled: open,
  });
  const historyQuery = useQuery({
    queryKey: ["reservation-history", selected?.id],
    queryFn: () => getReservationHistory(token, selected!.id),
    enabled: !!selected?.id,
  });

  const reservations = useMemo(() => reservationsQuery.data ?? [], [reservationsQuery.data]);
  const units = useMemo(() => unitsQuery.data ?? [], [unitsQuery.data]);
  const categories = useMemo(() => categoriesQuery.data ?? [], [categoriesQuery.data]);
  const folios = useMemo(() => foliosQuery.data ?? [], [foliosQuery.data]);

  const coveringDay = useMemo(
    () => reservations.filter((row) => row.check_in_date <= dayIso && dayIso < row.check_out_date),
    [reservations, dayIso],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return coveringDay.filter((row) => {
      if (statusFilter !== "all" && row.status_code !== statusFilter) return false;
      if (roomFilter !== "all" && (row.accommodation_unit_id ?? "__unassigned__") !== roomFilter) return false;
      if (q && !`${row.code} ${row.guest_name ?? ""} ${row.accommodation_unit_name ?? ""}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [coveringDay, statusFilter, roomFilter, query]);

  const arrivals = reservations.filter((row) => row.check_in_date === dayIso);
  const departures = reservations.filter((row) => row.check_out_date === dayIso);
  const inHouse = coveringDay.filter((row) => row.status_code === "checked_in" || (row.check_in_date < dayIso && row.check_out_date > dayIso));
  const occupiedUnitIds = new Set(coveringDay.map((r) => r.accommodation_unit_id).filter(Boolean) as string[]);
  const availableRooms = Math.max(0, units.length - occupiedUnitIds.size);

  const unitRows = useMemo(() => {
    const categoryNameById = new Map(categories.map((c) => [c.id, c.name]));
    const knownIds = new Set(units.map((u) => u.id));
    const rows: { id: string; label: string; group: string }[] = units.map((u) => ({
      id: u.id,
      label: u.name ? `${u.name} (${u.code})` : u.code,
      group: categoryNameById.get(u.accommodation_category_id) ?? "Rooms",
    }));
    const seenExtra = new Set<string>();
    for (const row of coveringDay) {
      if (row.accommodation_unit_id && !knownIds.has(row.accommodation_unit_id) && !seenExtra.has(row.accommodation_unit_id)) {
        seenExtra.add(row.accommodation_unit_id);
        rows.push({ id: row.accommodation_unit_id, label: row.accommodation_unit_name ?? "Room", group: "Other" });
      }
    }
    if (coveringDay.some((r) => !r.accommodation_unit_id)) {
      rows.push({ id: "__unassigned__", label: "Unassigned", group: "Other" });
    }
    return rows;
  }, [units, coveringDay, categories]);

  const rowsToShow = useMemo(() => {
    const base = roomFilter === "all" ? unitRows : unitRows.filter((r) => r.id === roomFilter);
    // Hide empty rows when a filter/search is active to reduce noise.
    if (statusFilter === "all" && !query.trim() && roomFilter === "all") return base;
    const idsWithData = new Set(filtered.map((r) => r.accommodation_unit_id ?? "__unassigned__"));
    const shown = base.filter((r) => idsWithData.has(r.id));
    return shown.length > 0 ? shown : base;
  }, [unitRows, roomFilter, statusFilter, query, filtered]);

  const dayDate = parseIsoDate(dayIso);
  const isToday = dayIso === todayIso();
  const nowMinutes = now.getHours() * 60 + now.getMinutes();
  const nowPct = (nowMinutes / (24 * 60)) * 100;

  const shiftDay = (delta: number) => setDayIso((cur) => addDaysIsoLocal(cur, delta));

  const occupancyPct = units.length > 0 ? Math.round((occupiedUnitIds.size / units.length) * 100) : 0;
  const summary = [
    { label: t("dayview.totalReservations"), value: String(coveringDay.length) },
    { label: t("dayview.totalGuests"), value: String(coveringDay.reduce((s, r) => s + guestCount(r), 0)) },
    { label: t("dayview.adults"), value: String(coveringDay.reduce((s, r) => s + (r.adults ?? 1), 0)) },
    { label: t("dayview.children"), value: String(coveringDay.reduce((s, r) => s + (r.children ?? 0), 0)) },
    { label: t("dayview.expectedArrivals"), value: String(arrivals.length) },
    { label: t("dayview.expectedDepartures"), value: String(departures.length) },
    { label: t("dayview.inHouseGuests"), value: String(inHouse.reduce((s, r) => s + guestCount(r), 0)) },
    { label: t("dayview.occupiedRooms"), value: String(occupiedUnitIds.size) },
    { label: t("dayview.availableRooms"), value: String(availableRooms) },
    { label: "Occupancy", value: `${occupancyPct}%` },
  ];

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={dayDate.toLocaleDateString(undefined, { weekday: "long", year: "numeric", month: "long", day: "numeric" })}
      panelClassName="max-w-[96vw] sm:max-w-[96vw]"
    >
      <div className="grid gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="secondary" aria-label={t("dayview.prevDay")} onClick={() => shiftDay(-1)}>
              <ChevronLeft size={16} aria-hidden="true" />
            </Button>
            <Button variant="secondary" onClick={() => setDayIso(todayIso())}>
              <CalendarClock size={16} aria-hidden="true" />
              {t("ui.today")}
            </Button>
            <Button variant="secondary" aria-label={t("dayview.nextDay")} onClick={() => shiftDay(1)}>
              <ChevronRight size={16} aria-hidden="true" />
            </Button>
          </div>
          <div className="inline-flex items-center gap-2 rounded-full border border-line bg-canvas/60 px-3 py-1.5 text-xs font-medium text-muted">
            <Clock size={14} aria-hidden="true" className="text-brand-strong" />
            <span>Current time: {now.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })}</span>
          </div>
        </div>

        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {summary.map((card) => (
            <StatCard key={card.label} label={card.label} value={card.value} />
          ))}
        </div>

        <div className="flex flex-wrap items-end gap-3">
          <label className="grid min-w-[180px] gap-1 text-sm font-medium text-ink">
            {t("dayview.statusFilter")}
            <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value as (typeof STATUS_OPTIONS)[number])}>
              <option value="all">{t("ui.all")}</option>
              {STATUS_OPTIONS.filter((s) => s !== "all").map((s) => (
                <option key={s} value={s}>{s.replaceAll("_", " ")}</option>
              ))}
            </Select>
          </label>
          <label className="grid min-w-[180px] gap-1 text-sm font-medium text-ink">
            {t("dayview.room")}
            <Select value={roomFilter} onChange={(e) => setRoomFilter(e.target.value)}>
              <option value="all">{t("ui.all")}</option>
              {unitRows.map((r) => (
                <option key={r.id} value={r.id}>{r.label}</option>
              ))}
            </Select>
          </label>
          <label className="grid min-w-[220px] flex-1 gap-1 text-sm font-medium text-ink">
            <span className="inline-flex items-center gap-1.5"><Search size={14} aria-hidden="true" />{t("dayview.search")}</span>
            <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t("dayview.searchReservations")} />
          </label>
          {(statusFilter !== "all" || roomFilter !== "all" || query) && (
            <Button variant="secondary" onClick={() => { setStatusFilter("all"); setRoomFilter("all"); setQuery(""); }}>
              <X size={14} aria-hidden="true" />{t("dayview.clearFilters")}
            </Button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs text-muted">
          <span className="font-medium text-ink">Status:</span>
          {["confirmed", "tentative", "checked_in", "checked_out", "cancelled", "no_show"].map((s) => (
            <span key={s} className="inline-flex items-center gap-1.5">
              <span aria-hidden="true" className={cn("h-2.5 w-2.5 rounded-full", s === "confirmed" ? "bg-success" : s === "checked_in" ? "bg-brand" : s === "checked_out" ? "bg-muted" : s === "cancelled" ? "bg-danger" : s === "no_show" ? "bg-warning" : "bg-accent")} />
              {s.replaceAll("_", " ")}
            </span>
          ))}
          <span className="inline-flex items-center gap-1.5"><span aria-hidden="true" className="h-2.5 w-2.5 rounded-full border border-dashed border-muted bg-canvas" />{t("dayview.available").toLowerCase()}</span>
        </div>

        <div className="overflow-auto rounded-card border border-line">
          <div className="min-w-[980px]">
            <div className="sticky top-0 z-20 grid border-b border-line bg-surface/95 backdrop-blur" style={{ gridTemplateColumns: "180px 1fr" }}>
              <div className="sticky left-0 z-30 border-r border-line bg-surface px-3 py-2 text-xs font-semibold uppercase tracking-wide text-muted">{t("dayview.room")}</div>
              <div className="relative grid" style={{ gridTemplateColumns: "repeat(24, minmax(0, 1fr))" }}>
                {HOURS.map((h) => (
                  <div key={h} className="border-l border-line/70 px-1 py-2 text-center text-[11px] font-medium text-muted">
                    {String(h).padStart(2, "0")}:00
                  </div>
                ))}
                {isToday && (
                  <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 z-20 w-px bg-danger" style={{ left: `${nowPct}%` }}>
                    <span className="absolute -top-0.5 -left-1 h-2 w-2 rounded-full bg-danger" />
                  </div>
                )}
              </div>
            </div>

            {rowsToShow.length === 0 ? (
              <div className="p-6 text-sm text-muted">{t("dayview.noRooms")}</div>
            ) : (
              (() => {
                const groups: { name: string; rows: typeof rowsToShow }[] = [];
                for (const row of rowsToShow) {
                  const g = groups[groups.length - 1];
                  if (!g || g.name !== row.group) groups.push({ name: row.group, rows: [row] });
                  else g.rows.push(row);
                }
                return groups.flatMap((group) => [
                  <div key={`group-${group.name}`} className="grid border-b border-line/70 bg-canvas/50" style={{ gridTemplateColumns: "180px 1fr" }}>
                    <div className="sticky left-0 z-10 border-r border-line bg-canvas/70 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wide text-muted">{group.name}</div>
                    <div className="px-3 py-1.5 text-[11px] text-muted">{group.rows.length} room{group.rows.length === 1 ? "" : "s"}</div>
                  </div>,
                  ...group.rows.map((room) => {
                const roomRes = filtered.filter((r) => (r.accommodation_unit_id ?? "__unassigned__") === room.id);
                // simple lane packing for overlaps
                const lanes: Reservation[][] = [];
                for (const row of roomRes) {
                  const range = blockRange(row, dayIso);
                  let placed = false;
                  for (const lane of lanes) {
                    const last = lane[lane.length - 1];
                    const lastRange = last ? blockRange(last, dayIso) : null;
                    if (!lastRange || range.startMin >= lastRange.endMin) {
                      lane.push(row);
                      placed = true;
                      break;
                    }
                  }
                  if (!placed) lanes.push([row]);
                }
                const laneCount = Math.max(1, lanes.length);
                const rowHeight = 44 + (laneCount - 1) * 40;
                return (
                  <div key={room.id} className="grid border-b border-line/70 last:border-b-0" style={{ gridTemplateColumns: "180px 1fr", minHeight: rowHeight }}>
                    <div className="sticky left-0 z-10 flex items-start border-r border-line bg-surface px-3 py-2 text-sm font-medium text-ink">
                      <span className="truncate" title={room.label}>{room.label}</span>
                    </div>
                    <div
                      className="relative"
                      style={{ minHeight: rowHeight }}
                      onDragOver={(e) => { if (e.dataTransfer.types.includes("text/reservation-id")) e.preventDefault(); }}
                      onDrop={(e) => {
                        e.preventDefault();
                        const id = e.dataTransfer.getData("text/reservation-id");
                        const row = reservations.find((r) => r.id === id);
                        if (!row) return;
                        const targetUnitId = room.id === "__unassigned__" ? null : room.id;
                        if ((row.accommodation_unit_id ?? null) === targetUnitId) return;
                        setPendingMove({ row, unitId: targetUnitId, unitLabel: room.label });
                      }}
                    >
                      <div className="absolute inset-0 grid" style={{ gridTemplateColumns: "repeat(24, minmax(0, 1fr))" }}>
                        {HOURS.map((h) => (
                          <button
                            key={h}
                            type="button"
                            title={`Create reservation at ${String(h).padStart(2, "0")}:00`}
                            className="relative border-l border-line/50 hover:bg-brand-soft/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand/40"
                            onClick={() => {
                              const checkOut = addDaysIsoLocal(dayIso, 1);
                              const params = new URLSearchParams({ new: "1", check_in: dayIso, check_out: checkOut });
                              if (room.id !== "__unassigned__") params.set("unit", room.id);
                              window.location.hash = `reservations?${params.toString()}`;
                            }}
                          >
                            <span aria-hidden="true" className="pointer-events-none absolute inset-y-0 left-1/2 border-l border-dashed border-line/30" />
                          </button>
                        ))}
                      </div>
                      {isToday && (
                        <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 z-10 w-px bg-danger/70" style={{ left: `${nowPct}%` }} />
                      )}
                      {lanes.flatMap((lane, laneIndex) =>
                        lane.map((row) => {
                          const range = blockRange(row, dayIso);
                          const left = (range.startMin / (24 * 60)) * 100;
                          const width = ((range.endMin - range.startMin) / (24 * 60)) * 100;
                          const guest = row.guest_name || "Guest";
                          const continuing = range.continuesBefore || range.continuesAfter;
                          const isArrival = row.check_in_date === dayIso;
                          const isDeparture = row.check_out_date === addDaysIsoLocal(dayIso, 1);
                          const stayTag = isArrival && isDeparture ? "IN/OUT" : isArrival ? "ARRIVAL" : isDeparture ? "DEPARTURE" : continuing ? "IN HOUSE" : "STAY";
                          return (
                            <button
                              key={row.id}
                              type="button"
                              draggable
                              onDragStart={(e) => { e.dataTransfer.setData("text/reservation-id", row.id); e.dataTransfer.effectAllowed = "move"; }}
                              onClick={() => setSelected(row)}
                              className={cn(
                                "absolute z-10 cursor-grab overflow-hidden rounded-md border px-2 py-1 text-left text-[11px] leading-tight shadow-sm transition hover:brightness-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand active:cursor-grabbing",
                                statusTone(row.status_code),
                              )}
                              style={{
                                left: `calc(${left}% + 2px)`,
                                width: `calc(${Math.max(width, 4)}% - 4px)`,
                                top: 4 + laneIndex * 38,
                                height: 34,
                              }}
                              title={`${guest} · ${row.code} · ${fmtHour(range.startMin)}-${fmtHour(range.endMin)}`}
                            >
                              <div className="flex items-center justify-between gap-1">
                                <span className="truncate font-semibold">{guest}</span>
                                <span className="shrink-0 rounded bg-surface/70 px-1 text-[9px] font-semibold uppercase tracking-wide opacity-90">{stayTag}</span>
                              </div>
                              <div className="truncate opacity-80">
                                {row.code} · {row.adults ?? 1}A {(row.children ?? 0) > 0 ? `${row.children}C` : ""} · {fmtHour(range.startMin)}-{fmtHour(range.endMin)}
                              </div>
                            </button>
                          );
                        }),
                      )}
                    </div>
                  </div>
                );
              }),
                ]);
              })()
            )}
          </div>
        </div>

        <p className="text-xs text-muted">{t("dayview.timelineNote")} Drag a reservation block to another room row to move it (confirmation required).</p>
      </div>

      <Modal
        open={selected !== null}
        onClose={() => setSelected(null)}
        title={selected ? `${selected.code} · ${selected.guest_name || "Guest"}` : "Reservation"}
        panelClassName="max-w-2xl"
      >
        {selected && (
          <div className="grid gap-4 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={selected.status_code} />
              <span className="text-muted">{selected.property_name || selected.property_code || ""}</span>
            </div>
            <dl className="grid gap-2 sm:grid-cols-2">
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">{t("dayview.detail.guest")}</dt><dd className="text-ink">{selected.guest_name || "—"}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">{t("dayview.detail.contact")}</dt><dd className="text-ink">{selected.guest_email || selected.guest_phone || "—"}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">Reference</dt><dd className="text-ink">{selected.code}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">Room</dt><dd className="text-ink">{selected.accommodation_unit_name || (selected.accommodation_unit_id ? "Assigned room" : "Unassigned")}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">Guests</dt><dd className="text-ink">{selected.adults ?? 1} adult{(selected.adults ?? 1) === 1 ? "" : "s"}{(selected.children ?? 0) > 0 ? `, ${selected.children} child${selected.children === 1 ? "" : "ren"}` : ""} ({guestCount(selected)} total)</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">{t("dayview.detail.nights")}</dt><dd className="text-ink">{nightsBetween(selected.check_in_date, selected.check_out_date)}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">{t("dayview.detail.checkIn")}</dt><dd className="text-ink">{selected.check_in_date}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">{t("dayview.detail.checkOut")}</dt><dd className="text-ink">{selected.check_out_date}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">{t("dayview.detail.total")}</dt><dd className="text-ink">{selected.total_amount}</dd></div>
              <div><dt className="text-xs font-medium uppercase tracking-wide text-muted">{t("dayview.detail.source")}</dt><dd className="text-ink">{selected.source || "direct"}</dd></div>
            </dl>
            {(() => {
              const folio = folios.find((f) => f.reservation_code === selected.code);
              return (
                <div className="grid gap-3 border-t border-line/70 pt-3">
                  <div className="grid gap-2 sm:grid-cols-2">
                    <div><p className="text-xs font-medium uppercase tracking-wide text-muted">Folio</p><p className="text-ink">{folio ? `${folio.code} · ${folio.status}` : "—"}</p></div>
                    <div><p className="text-xs font-medium uppercase tracking-wide text-muted">Balance</p><p className="text-ink">{folio?.balance ?? "—"}</p></div>
                  </div>
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-muted">Reservation history</p>
                    {historyQuery.isLoading ? (
                      <p className="mt-1 text-sm text-muted">Loading…</p>
                    ) : (historyQuery.data ?? []).length === 0 ? (
                      <p className="mt-1 text-sm text-muted">No history recorded.</p>
                    ) : (
                      <ul className="mt-2 grid gap-1.5">
                        {(historyQuery.data ?? []).slice(0, 6).map((h) => (
                          <li key={h.id} className="flex items-center justify-between gap-3 rounded-control bg-canvas/40 px-2 py-1.5 text-xs">
                            <span className="font-medium text-ink">{h.change_type.replaceAll("_", " ")}</span>
                            <span className="text-muted">{new Date(h.changed_at).toLocaleString()}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
              );
            })()}
            <div className="flex flex-wrap gap-2 border-t border-line/70 pt-3">
              <Button variant="secondary" onClick={() => { window.location.hash = `reservations?reservation=${selected.id}`; }}>Open in Bookings</Button>
              {selected.status_code === "confirmed" && (
                <Button onClick={() => actionMutation.mutate({ id: selected.id, action: "check-in" })} disabled={actionMutation.isPending}>Check in</Button>
              )}
              {selected.status_code === "checked_in" && (
                <Button onClick={() => actionMutation.mutate({ id: selected.id, action: "check-out" })} disabled={actionMutation.isPending}>Check out</Button>
              )}
              {selected.status_code === "tentative" && (
                <Button onClick={() => actionMutation.mutate({ id: selected.id, action: "confirm" })} disabled={actionMutation.isPending}>Confirm</Button>
              )}
              {(selected.status_code === "tentative" || selected.status_code === "confirmed") && (
                <Button variant="danger" onClick={() => setConfirmAction({ row: selected, action: "cancel" })} disabled={actionMutation.isPending}>Cancel</Button>
              )}
              {selected.status_code === "confirmed" && (
                <Button variant="secondary" onClick={() => setConfirmAction({ row: selected, action: "no-show" })} disabled={actionMutation.isPending}>No show</Button>
              )}
            </div>
          </div>
        )}
      </Modal>
      <ConfirmDialog
        open={confirmAction !== null}
        title={confirmAction?.action === "cancel" ? "Cancel reservation?" : "Mark as no-show?"}
        description="This action updates the reservation status."
        confirmLabel={confirmAction?.action === "cancel" ? "Cancel reservation" : "Mark no-show"}
        confirmVariant="danger"
        onConfirm={() => {
          if (confirmAction) actionMutation.mutate({ id: confirmAction.row.id, action: confirmAction.action });
          setConfirmAction(null);
        }}
        onCancel={() => setConfirmAction(null)}
      />
      <ConfirmDialog
        open={pendingMove !== null}
        title="Move reservation to another room?"
        description={pendingMove ? `Move ${pendingMove.row.code} (${pendingMove.row.guest_name || "Guest"}) to ${pendingMove.unitLabel}?` : undefined}
        confirmLabel="Move room"
        onConfirm={() => {
          if (pendingMove) moveMutation.mutate({ row: pendingMove.row, unitId: pendingMove.unitId });
        }}
        onCancel={() => setPendingMove(null)}
      />
    </Modal>
  );
}
