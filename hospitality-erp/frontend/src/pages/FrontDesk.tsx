import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BedDouble, Calendar, Building2, LogIn, LogOut } from "lucide-react";
import { useState } from "react";
import {
  listReservations,
  listProperties,
  reservationAction,
  type Reservation,
} from "../api";
import { Button } from "../components/ui/button";
import { StatusBadge } from "../components/ui/badge";
import { Combobox } from "../components/ui/combobox";
import { PageHeader, Section } from "../components/layout/page";
import { toast } from "../components/ui/toast";
import { formatDate, formatMoney } from "../lib/format";
import { todayIso } from "../lib/dates";
import { t } from "../i18n/messages";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { Skeleton } from "../components/ui/skeleton";
import { ConfirmDialog } from "../components/ui/confirm-dialog";

interface Props {
  token: string;
  onNavigate?: (id: string) => void;
}

const today = todayIso();

export function FrontDesk({ token, onNavigate }: Props) {
  const queryClient = useQueryClient();
  const [selectedDate, setSelectedDate] = useState(today);
  const [selectedProperty, setSelectedProperty] = useState<string>("");
  const [pendingAction, setPendingAction] = useState<{ reservation: Reservation; action: "check-in" | "check-out" } | null>(null);

  const properties = useQuery({
    queryKey: ["properties"],
    queryFn: () => listProperties(token),
  });

  const reservations = useQuery({
    queryKey: ["frontdesk-reservations", selectedDate, selectedProperty],
    queryFn: () => listReservations(token),
  });

  const transition = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "check-in" | "check-out" }) =>
      reservationAction(token, id, action),
    onSuccess: (_data, variables) => {
      toast(variables.action === "check-in" ? t("home.checkedIn") : t("home.checkedOut"), "success");
    },
    onError: (error: Error) => {
      toast(error.message, "error");
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["frontdesk-reservations"] });
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
      void queryClient.invalidateQueries({ queryKey: ["home-reservations"] });
    },
  });

  const allReservations = reservations.data ?? [];
  const filteredReservations = selectedProperty
    ? allReservations.filter((r) => r.property_id === selectedProperty)
    : allReservations;

  const arrivals = filteredReservations.filter(
    (row) => row.check_in_date === selectedDate && ["tentative", "confirmed"].includes(row.status_code),
  );
  const inHouse = filteredReservations.filter((row) => row.status_code === "checked_in");
  const departures = inHouse.filter((row) => row.check_out_date === selectedDate);

  const propertyOptions = [
    { value: "", label: t("frontdesk.allProperties") },
    ...(properties.data ?? []).map((p) => ({ value: p.id, label: `${p.code} - ${p.name}` })),
  ];

  function ReservationCard({ reservation, type }: { reservation: Reservation; type: "arrival" | "in-house" | "departure" }) {
    const isArrival = type === "arrival";
    const isDeparture = type === "departure";

    return (
      <div className="rounded-card border border-line bg-surface p-4 shadow-card transition-all hover:shadow-lift">
        <div className="mb-3 flex items-start justify-between gap-2">
          <div className="min-w-0 flex-1">
            <p className="font-semibold text-ink">{reservation.guest_name}</p>
            <p className="text-sm text-muted">{reservation.code}</p>
          </div>
          <StatusBadge status={reservation.status_code} />
        </div>

        <div className="mb-3 space-y-1 text-sm">
          <div className="flex items-center gap-2 text-muted">
            <Calendar size={14} aria-hidden="true" />
            <span>
              {formatDate(reservation.check_in_date)} → {formatDate(reservation.check_out_date)}
            </span>
          </div>
          {reservation.accommodation_unit_name && (
            <div className="flex items-center gap-2 text-muted">
              <BedDouble size={14} aria-hidden="true" />
              <span>{reservation.accommodation_unit_name}</span>
            </div>
          )}
          <div className="flex items-center gap-2 text-muted">
            <Building2 size={14} aria-hidden="true" />
            <span>{reservation.property_name || reservation.property_code}</span>
          </div>
        </div>

        <div className="mb-3 flex items-baseline justify-between">
          <span className="text-sm text-muted">{t("frontdesk.balance")}</span>
          <span className="font-semibold text-ink">{formatMoney(reservation.total_amount)}</span>
        </div>

        {(isArrival || isDeparture) && (
          <Button
            variant={isArrival ? "default" : "secondary"}
            className="w-full"
            disabled={transition.isPending}
            onClick={() =>
              setPendingAction({ reservation, action: isArrival ? "check-in" : "check-out" })
            }
          >
            {isArrival ? t("home.checkIn") : t("home.checkOut")}
          </Button>
        )}

        {onNavigate ? (
          <Button
            variant="ghost"
            className="mt-2 w-full text-xs"
            onClick={() => onNavigate("reservations")}
          >
            {t("frontdesk.viewDetails")}
          </Button>
        ) : (
          <a
            href="#reservations"
            className="mt-2 inline-flex min-h-8 w-full items-center justify-center rounded-control px-3 text-xs font-medium text-muted transition-colors hover:bg-canvas hover:text-ink"
          >
            {t("frontdesk.viewDetails")}
          </a>
        )}
      </div>
    );
  }

  if (reservations.isLoading) {
    return (
      <div className="grid gap-6">
        <PageHeader title="Front Desk" subtitle="Manage arrivals, departures, and in-house guests" />
        <div className="grid gap-4 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="space-y-3">
              <Skeleton className="h-8 w-32" />
              <div className="space-y-2">
                {[1, 2, 3].map((j) => (
                  <Skeleton key={j} className="h-40 rounded-card" />
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (reservations.error) {
    return (
      <div className="grid gap-6">
        <PageHeader title="Front Desk" subtitle="Manage arrivals, departures, and in-house guests" />
        <ErrorState message={reservations.error.message} onRetry={() => void reservations.refetch()} />
      </div>
    );
  }

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("frontdesk.title")}
        subtitle={t("frontdesk.subtitle")}
        actions={<a href="#reservations" className="inline-flex min-h-11 items-center justify-center rounded-full border border-line bg-surface px-4 py-2 text-[13px] font-semibold text-ink hover:border-brand/40 hover:bg-brand-soft/50">Open Bookings</a>}
      />

      {/* Filters */}
      <Section title={t("frontdesk.filters")} actions={null}>
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <label htmlFor="frontdesk-date" className="type-caption">
              {t("frontdesk.date")}
            </label>
            <Calendar size={16} aria-hidden="true" className="text-muted" />
            <input
              id="frontdesk-date"
              type="date"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="min-h-11 rounded-control border border-line bg-surface px-3 text-sm text-ink"
            />
          </div>
          <div className="flex items-center gap-2">
            <Building2 size={16} aria-hidden="true" className="text-muted" />
            <Combobox
              options={propertyOptions}
              value={selectedProperty}
              onChange={setSelectedProperty}
              placeholder={t("frontdesk.allProperties")}
              emptyMessage={t("frontdesk.noProperties")}
              emptyAction={<a href="#properties" className="font-medium text-brand-strong underline">{t("frontdesk.createProperty")}</a>}
            />
          </div>
        </div>
      </Section>

      {/* Stats */}
      <ConfirmDialog
        open={pendingAction !== null}
        title={
          pendingAction?.action === "check-in"
            ? t("frontdesk.checkinConfirmTitle", { code: pendingAction.reservation.code })
            : t("frontdesk.checkoutConfirmTitle", { code: pendingAction?.reservation.code ?? "" })
        }
        description={
          pendingAction?.action === "check-in"
            ? t("frontdesk.checkinConfirmDescription", {
                guest: pendingAction.reservation.guest_name || t("guests.name"),
                room: pendingAction.reservation.accommodation_unit_name || t("reservations.noUnit"),
              })
            : t("frontdesk.checkoutConfirmDescription", {
                guest: pendingAction?.reservation.guest_name || t("guests.name"),
                room: pendingAction?.reservation.accommodation_unit_name || t("reservations.noUnit"),
              })
        }
        confirmLabel={
          pendingAction?.action === "check-in"
            ? t("frontdesk.checkinConfirmButton")
            : t("frontdesk.checkoutConfirmButton")
        }
        confirmVariant={pendingAction?.action === "check-in" ? "default" : "danger"}
        busy={transition.isPending}
        onCancel={() => setPendingAction(null)}
        onConfirm={() => {
          if (pendingAction) {
            transition.mutate(
              { id: pendingAction.reservation.id, action: pendingAction.action },
              { onSettled: () => setPendingAction(null) },
            );
          }
        }}
      />

      <div className="flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2 rounded-full bg-brand-soft px-4 py-2">
          <LogIn size={16} aria-hidden="true" className="text-brand-strong" />
          <span className="text-sm font-semibold text-brand-strong">{arrivals.length} {t("frontdesk.arrivals")}</span>
        </div>
        <div className="flex items-center gap-2 rounded-full bg-canvas px-4 py-2">
          <BedDouble size={16} aria-hidden="true" className="text-muted" />
          <span className="text-sm font-semibold text-ink">{inHouse.length} {t("frontdesk.inHouse")}</span>
        </div>
        <div className="flex items-center gap-2 rounded-full bg-accent-soft px-4 py-2">
          <LogOut size={16} aria-hidden="true" className="text-accent-strong" />
          <span className="text-sm font-semibold text-accent-strong">{departures.length} {t("frontdesk.departures")}</span>
        </div>
      </div>

      {/* Board */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Arrivals */}
        <Section
          title={t("frontdesk.arrivals")}
          actions={
            <span className="type-caption">
              {arrivals.length === 1 ? t("home.movementOne") : t("home.movements", { count: arrivals.length })}
            </span>
          }
        >
          {reservations.isLoading ? (
            <div className="grid gap-3">{Array.from({ length: 2 }).map((_, i) => <Skeleton key={i} className="h-36 rounded-card" />)}</div>
          ) : arrivals.length === 0 ? (
            <EmptyState title={t("frontdesk.noArrivals")} description={t("frontdesk.noArrivalsDesc", { date: formatDate(selectedDate) })} />
          ) : (
            <div className="grid gap-3">
              {arrivals.map((reservation) => (
                <ReservationCard key={reservation.id} reservation={reservation} type="arrival" />
              ))}
            </div>
          )}
        </Section>

        {/* In-house */}
        <Section
          title={t("frontdesk.inHouse")}
          actions={
            <span className="type-caption">
              {inHouse.length === 1 ? t("home.movementOne") : t("home.movements", { count: inHouse.length })}
            </span>
          }
        >
          {reservations.isLoading ? (
            <div className="grid gap-3">{Array.from({ length: 2 }).map((_, i) => <Skeleton key={i} className="h-36 rounded-card" />)}</div>
          ) : inHouse.length === 0 ? (
            <EmptyState title={t("frontdesk.noInHouse")} description={t("frontdesk.noInHouseDesc")} />
          ) : (
            <div className="grid gap-3">
              {inHouse.map((reservation) => (
                <ReservationCard key={reservation.id} reservation={reservation} type="in-house" />
              ))}
            </div>
          )}
        </Section>

        {/* Departures */}
        <Section
          title={t("frontdesk.departures")}
          actions={
            <span className="type-caption">
              {departures.length === 1 ? t("home.movementOne") : t("home.movements", { count: departures.length })}
            </span>
          }
        >
          {reservations.isLoading ? (
            <div className="grid gap-3">{Array.from({ length: 2 }).map((_, i) => <Skeleton key={i} className="h-36 rounded-card" />)}</div>
          ) : departures.length === 0 ? (
            <EmptyState title={t("frontdesk.noDepartures")} description={t("frontdesk.noDeparturesDesc", { date: formatDate(selectedDate) })} />
          ) : (
            <div className="grid gap-3">
              {departures.map((reservation) => (
                <ReservationCard key={reservation.id} reservation={reservation} type="departure" />
              ))}
            </div>
          )}
        </Section>
      </div>
    </div>
  );
}
