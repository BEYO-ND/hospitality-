import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Loader2, Printer } from "lucide-react";
import { useEffect, useState } from "react";
import { flushSync } from "react-dom";
import { Controller, useForm } from "react-hook-form";
import { z } from "zod";
import {
  ApiError,
  createGuestProfile,
  createReservation,
  getReservation,
  getReservationHistory,
  listAccommodationCategories,
  listAccommodationUnits,
  listGuestProfiles,
  listProperties,
  listBookingRequests,
  listReservations,
  quoteRate,
  reservationAction,
  updateReservation,
  requestIdOf,
  type Reservation,
  type ReservationActionName,
} from "../api";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Combobox } from "../components/ui/combobox";
import { DataTable } from "../components/ui/data-table";
import { Drawer } from "../components/ui/drawer";
import { Modal } from "../components/ui/modal";
import { toast } from "../components/ui/toast";
import { DetailSkeleton } from "../components/ui/skeleton";
import { PageHeader } from "../components/layout/page";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { MoneyInput } from "../components/ui/money-input";
import { SubmitButton } from "../components/ui/submit-button";
import { FormErrorSummary } from "../components/ui/form-error-summary";
import { ErrorState } from "../components/feedback/error-state";
import { formatDate, formatDateTime, formatMoney, normalizeAmount } from "../lib/format";
import { CopyText } from "../components/ui/copy-text";
import { addDaysIso, todayIso } from "../lib/dates";
import { useDebouncedValue } from "../lib/use-debounced-value";
import { InlineError } from "../components/feedback/inline-error";
import { t } from "../i18n/messages";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { useHashParam } from "../lib/use-hash-route";
import { usePrint } from "../lib/use-print";
import { PrintSection } from "../components/ui/print-section";

import { WebsiteRequestsPanel } from "./WebsiteRequestsPanel";

interface Props {
  token: string;
  defaultPropertyId?: string;
}

const schema = z.object({
  property_id: z.string().uuid(t("reservations.errorUuid")),
  guest_profile_id: z.string().uuid(t("reservations.errorUuid")),
  accommodation_category_id: z.string().uuid(t("reservations.errorUuid")),
  accommodation_unit_id: z.string().uuid(t("reservations.errorUuid")).or(z.literal("")),
  status_code: z.enum(["tentative", "confirmed"]),
  check_in_date: z.string().min(1, t("reservations.errorRequired")),
  check_out_date: z.string().min(1, t("reservations.errorRequired")),
  base_amount: z.string().regex(/^\d+(\.\d+)?$/, t("reservations.errorAmount")),
});

type FormValues = z.infer<typeof schema>;

const defaults: FormValues = {
  property_id: "",
  guest_profile_id: "",
  accommodation_category_id: "",
  accommodation_unit_id: "",
  status_code: "tentative",
  check_in_date: "",
  check_out_date: "",
  base_amount: "0",
};

const DRAFT_KEY = "reservation-draft";
const LAST_PROPERTY_KEY = "hospitality-last-property";

const ACTIONS: Record<string, { label: string; action: ReservationActionName }[]> = {
  tentative: [
    { label: t("reservations.actionConfirm"), action: "confirm" },
    { label: t("reservations.actionCancel"), action: "cancel" },
    { label: t("reservations.actionNoShow"), action: "no-show" },
  ],
  confirmed: [
    { label: t("reservations.actionCheckIn"), action: "check-in" },
    { label: t("reservations.actionCancel"), action: "cancel" },
    { label: t("reservations.actionNoShow"), action: "no-show" },
  ],
  checked_in: [{ label: t("reservations.actionCheckOut"), action: "check-out" }],
};

function readDraft(): Partial<Record<string, string>> | null {
  try {
    return JSON.parse(localStorage.getItem(DRAFT_KEY) ?? "null");
  } catch {
    return null;
  }
}

export function Reservations({ token, defaultPropertyId }: Props) {
  const queryClient = useQueryClient();
  const [tabParam, setTabParam] = useHashParam("tab", "");
  const tab: "reservations" | "website-requests" = tabParam === "website-requests" ? "website-requests" : "reservations";
  const setTab = (next: "reservations" | "website-requests") => setTabParam(next === "website-requests" ? "website-requests" : "");
  const [draft] = useState(readDraft);
  const [draftSavedAt, setDraftSavedAt] = useState<number | null>(null);
  const [quickOpen, setQuickOpen] = useState(false);
  const [guestModalOpen, setGuestModalOpen] = useState(false);
  const [newGuest, setNewGuest] = useState({ guest_type: "individual" as "individual" | "company", first_name: "", last_name: "", company_name: "", email: "", phone: "" });
  const [quickStep, setQuickStep] = useState(0);
  const [transitioningId, setTransitioningId] = useState<string | null>(null);
  const [createdFlash, setCreatedFlash] = useState(false);
  const [quick, setQuick] = useState(() => ({
    property_id: defaultPropertyId ?? localStorage.getItem(LAST_PROPERTY_KEY) ?? "",
    guest_profile_id: "",
    accommodation_category_id: "",
    check_in_date: "",
    check_out_date: "",
  }));
  const quickReady = Object.values(quick).every((value) => value !== "");
  function createAnother() {
    setQuickStep(0);
    setQuick({
      ...quick,
      guest_profile_id: "",
      accommodation_category_id: "",
      check_in_date: "",
      check_out_date: "",
    });
    quickCreate.reset();
  }
  const [reservationParam, setReservationParam] = useHashParam("reservation", "");
  const [selectedId, setSelectedId] = useState<string | null>(reservationParam || null);
  useEffect(() => {
    setSelectedId(reservationParam || null);
    setRoomChangeUnit("");
  }, [reservationParam]);
  const [newParam, setNewParam] = useHashParam("new", "");
  const [guestParam, setGuestParam] = useHashParam("guest", "");
  const [checkInParam, setCheckInParam] = useHashParam("check_in", "");
  const [checkOutParam, setCheckOutParam] = useHashParam("check_out", "");
  const [unitParam, setUnitParam] = useHashParam("unit", "");
  const [confirmAction, setConfirmAction] = useState<ReservationActionName | null>(null);
  const [roomChangeUnit, setRoomChangeUnit] = useState("");
  const { printing, print, close: closePrint } = usePrint();
  const reservations = useQuery({ queryKey: ["reservations"], queryFn: () => listReservations(token) });
  const bookingRequests = useQuery({ queryKey: ["booking-requests", "badge"], queryFn: () => listBookingRequests(token, { source: "website" }) });
  const guests = useQuery({ queryKey: ["guest-profiles"], queryFn: () => listGuestProfiles(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const action = useMutation({
    mutationFn: (name: ReservationActionName) => reservationAction(token, selectedId!, name),
    onMutate: async (name) => {
      const nextStatus: Record<ReservationActionName, string> = {
        confirm: "confirmed",
        "check-in": "checked_in",
        "check-out": "checked_out",
        cancel: "cancelled",
        "no-show": "no_show",
      };
      await queryClient.cancelQueries({ queryKey: ["reservations"] });
      const previousList = queryClient.getQueryData<Reservation[]>(["reservations"]);
      const previousDetail = queryClient.getQueryData<Reservation>(["reservation", selectedId]);
      queryClient.setQueryData<Reservation[]>(["reservations"], (rows) =>
        rows?.map((row) => (row.id === selectedId ? { ...row, status_code: nextStatus[name] } : row)),
      );
      if (previousDetail) {
        queryClient.setQueryData<Reservation>(["reservation", selectedId], {
          ...previousDetail,
          status_code: nextStatus[name],
        });
      }
      return { previousList, previousDetail };
    },
    onSuccess: () => {
      toast(t("reservations.updated"), "success");
    },
    onError: (error: Error, _name, context) => {
      if (context?.previousList) {
        queryClient.setQueryData(["reservations"], context.previousList);
      }
      if (context?.previousDetail) {
        queryClient.setQueryData(["reservation", selectedId], context.previousDetail);
      }
      toast(error.message, "error");
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["reservation", selectedId] });
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
    },
  });
  const roomChange = useMutation({
    mutationFn: (accommodationUnitId: string) =>
      updateReservation(token, selectedId!, {
        accommodation_unit_id: accommodationUnitId || null,
        version: detail.data?.version,
      }),
    onSuccess: () => {
      toast(t("reservations.unitChanged"), "success");
      void queryClient.invalidateQueries({ queryKey: ["reservation", selectedId] });
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
      void queryClient.invalidateQueries({ queryKey: ["reservation-history", selectedId] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const history = useQuery({
    queryKey: ["reservation-history", selectedId],
    queryFn: () => getReservationHistory(token, selectedId!),
    enabled: selectedId !== null,
  });
  const detail = useQuery({
    queryKey: ["reservation", selectedId],
    queryFn: () => getReservation(token, selectedId!),
    enabled: selectedId !== null,
  });
  const categories = useQuery({
    queryKey: ["accommodation-categories"],
    queryFn: () => listAccommodationCategories(token),
  });
  const units = useQuery({ queryKey: ["accommodation-units"], queryFn: () => listAccommodationUnits(token) });
  const unitLabel = (unitId: string | null) => {
    if (!unitId) {
      return t("reservations.noUnit");
    }
    const unit = (units.data ?? []).find((row) => row.id === unitId);
    if (!unit) {
      return !units.data ? t("common.loading") : t("reservations.unknownUnit");
    }
    return unit.name ? `${unit.code} - ${unit.name}` : unit.code;
  };

  const {
    register,
    handleSubmit,
    reset,
    setValue,
    setError,
    setFocus,
    control,
    watch,
    formState: { errors, isDirty, isSubmitted, isValid },
  } = useForm<FormValues>({
    mode: "onChange",
    resolver: zodResolver(schema),
    defaultValues: {
      ...defaults,
      ...(draft ?? {}),
      property_id: draft?.property_id ?? defaultPropertyId ?? localStorage.getItem(LAST_PROPERTY_KEY) ?? "",
    },
  });
  const watched = watch();
  const selectedPropertyCategories = (categories.data ?? []).filter(
    (row) => !watched.property_id || row.property_id === watched.property_id,
  );
  const selectedPropertyUnits = (units.data ?? []).filter(
    (row) => !watched.property_id || row.property_id === watched.property_id,
  );
  const quickPropertyCategories = (categories.data ?? []).filter(
    (row) => !quick.property_id || row.property_id === quick.property_id,
  );
  const serialized = JSON.stringify(watched);

  useEffect(() => {
    const timeout = setTimeout(() => {
      localStorage.setItem(DRAFT_KEY, serialized);
      setDraftSavedAt(Date.now());
    }, 400);
    return () => clearTimeout(timeout);
  }, [serialized]);

  useUnsavedChanges(isDirty);
  const quoteKey = [
    watched.property_id,
    watched.accommodation_category_id,
    watched.check_in_date,
    watched.check_out_date,
  ].join("|");
  const debouncedQuoteKey = useDebouncedValue(quoteKey, 500);
  const quoteReady = debouncedQuoteKey.split("|").every((part) => part.length > 0);
  const quote = useQuery({
    queryKey: ["rate-quote", debouncedQuoteKey],
    enabled: quoteReady,
    retry: false,
    queryFn: () => {
      const [property_id, accommodation_category_id, check_in, check_out] = debouncedQuoteKey.split("|");
      return quoteRate(token, { property_id, accommodation_category_id, check_in, check_out });
    },
  });
  useEffect(() => {
    if (quote.data) {
      setValue("base_amount", quote.data.total);
    }
  }, [quote.data, setValue]);
  useEffect(() => {
    if (newParam !== "1") return;
    setTab("reservations");
    if (guestParam) setValue("guest_profile_id", guestParam, { shouldValidate: true });
    if (checkInParam) setValue("check_in_date", checkInParam, { shouldValidate: true });
    if (checkOutParam) setValue("check_out_date", checkOutParam, { shouldValidate: true });
    if (unitParam) setValue("accommodation_unit_id", unitParam, { shouldValidate: true });
    setNewParam("");
    setGuestParam("");
    setCheckInParam("");
    setCheckOutParam("");
    setUnitParam("");
    requestAnimationFrame(() => {
      const target = document.getElementById("new-reservation");
      target?.scrollIntoView?.({ behavior: "smooth", block: "start" });
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [newParam, guestParam, checkInParam, checkOutParam, unitParam]);
  const createGuest = useMutation({
    mutationFn: () =>
      createGuestProfile(token, {
        guest_type: newGuest.guest_type,
        first_name: newGuest.first_name || undefined,
        last_name: newGuest.last_name || undefined,
        company_name: newGuest.company_name || undefined,
        email: newGuest.email || undefined,
        phone: newGuest.phone || undefined,
      }),
    onSuccess: (created) => {
      toast("Guest created", "success");
      setGuestModalOpen(false);
      setNewGuest({ guest_type: "individual", first_name: "", last_name: "", company_name: "", email: "", phone: "" });
      void queryClient.invalidateQueries({ queryKey: ["guest-profiles"] });
      const guestId = (created as { id?: string }).id;
      if (guestId) {
        setValue("guest_profile_id", guestId, { shouldValidate: true });
        setQuick((q) => ({ ...q, guest_profile_id: guestId }));
      }
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const create = useMutation({
    mutationFn: (values: FormValues) =>
      createReservation(token, {
        ...values,
        base_amount: normalizeAmount(values.base_amount),
        accommodation_unit_id: values.accommodation_unit_id || undefined,
      }),
    // Optimistic insert, reconciled with the server row (or rolled back on failure).
    onMutate: async (values) => {
      await queryClient.cancelQueries({ queryKey: ["reservations"] });
      const previous = queryClient.getQueryData<Reservation[]>(["reservations"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<Reservation[]>(["reservations"], (rows = []) => [
        {
          id: tempId,
          code: "RSV-...",
          status_code: values.status_code,
          check_in_date: values.check_in_date,
          check_out_date: values.check_out_date,
          accommodation_unit_id: values.accommodation_unit_id || null,
          total_amount: values.base_amount,
        },
        ...rows,
      ]);
      return { previous, tempId };
    },
    onSuccess: (created, values, context) => {
      queryClient.setQueryData<Reservation[]>(["reservations"], (rows = []) =>
        rows.map((row) => (row.id === context?.tempId ? created : row)),
      );
      localStorage.removeItem(DRAFT_KEY);
      localStorage.setItem(LAST_PROPERTY_KEY, values.property_id);
      reset({ ...defaults, property_id: values.property_id });
      toast(t("reservations.created"), "success");
      setCreatedFlash(true);
      setTimeout(() => setCreatedFlash(false), 1500);
    },
    onError: (error: Error, _values, context) => {
      if (context?.previous) {
        queryClient.setQueryData(["reservations"], context.previous);
      }
      if (error instanceof ApiError && error.fieldErrors) {
        for (const [field, message] of Object.entries(error.fieldErrors)) {
          setError(field as keyof FormValues, { type: "server", message });
        }
      }
      toast(error.message, "error");
    },
    onSettled: () => void queryClient.invalidateQueries({ queryKey: ["reservations"] }),
  });

  const quickCreate = useMutation({
    mutationFn: () =>
      createReservation(token, {
        ...quick,
        status_code: "tentative",
        base_amount: "0",
      }),
    // Optimistic insert: the row shows up immediately and is reconciled with
    // the server response (or removed on failure).
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["reservations"] });
      const previous = queryClient.getQueryData<Reservation[]>(["reservations"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<Reservation[]>(["reservations"], (rows = []) => [
        {
          id: tempId,
          code: "RSV-...",
          status_code: "tentative",
          check_in_date: quick.check_in_date,
          check_out_date: quick.check_out_date,
          accommodation_unit_id: null,
          total_amount: "0",
        },
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (error: Error, _variables, context) => {
      if (context?.previous) {
        queryClient.setQueryData(["reservations"], context.previous);
      }
      toast(error.message, "error");
    },
    onSuccess: (created, _variables, context) => {
      queryClient.setQueryData<Reservation[]>(["reservations"], (rows = []) =>
        rows.map((row) => (row.id === context?.tempId ? created : row)),
      );
      toast(t("reservations.created"), "success");
    },
    onSettled: () => void queryClient.invalidateQueries({ queryKey: ["reservations"] }),
  });

  /** Opens the detail drawer, morphing the clicked row into it when supported. */
  function openReservation(row: Reservation) {
    const doc = document as Document & {
      startViewTransition?: (callback: () => void) => { finished: Promise<void> };
    };
    const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches;
    if (!doc.startViewTransition || reducedMotion) {
      setSelectedId(row.id);
      setReservationParam(row.id);
      return;
    }
    setTransitioningId(row.id);
    const transition = doc.startViewTransition(() => {
      flushSync(() => {
        setSelectedId(row.id);
        setReservationParam(row.id);
      });
    });
    transition.finished
      .catch(() => undefined)
      .finally(() => setTransitioningId(null));
  }

  const quickSteps = [
    { title: t("reservations.stepGuest"), valid: quick.property_id !== "" && quick.guest_profile_id !== "" },
    {
      title: t("reservations.stepStay"),
      valid: quick.accommodation_category_id !== "" && quick.check_in_date !== "" && quick.check_out_date !== "",
    },
    { title: t("reservations.stepConfirm"), valid: true },
  ];
  function lookupLabel(data: Array<{ id: string; name?: string | null }> | undefined, id: string): string {
    const match = data?.find((row) => row.id === id)?.name;
    if (match) return match;
    return data ? "—" : t("common.loading");
  }
  const quickReview = [
    [t("reservations.property"), lookupLabel(properties.data, quick.property_id)],
    [t("reservations.guestProfile"), lookupLabel(guests.data, quick.guest_profile_id)],
    [t("reservations.category"), lookupLabel(categories.data, quick.accommodation_category_id)],
    [t("reservations.checkIn"), formatDate(quick.check_in_date)],
    [t("reservations.checkOut"), formatDate(quick.check_out_date)],
  ];
  function closeQuick() {
    setQuickOpen(false);
    setQuickStep(0);
    quickCreate.reset();
  }

  return (
    <section>
      <PageHeader
        title={t("reservations.title")}
        subtitle="Manage reservations and review website booking requests in one place."
        actions={
          tab === "reservations" ? (
            <Button variant="secondary" onClick={() => setQuickOpen(true)}>
              {t("reservations.quickCreate")}
            </Button>
          ) : null
        }
      />

      <div className="mb-5 inline-flex flex-wrap gap-1 rounded-full border border-line bg-canvas/70 p-1">
        <button
          type="button"
          aria-pressed={tab === "reservations"}
          onClick={() => setTab("reservations")}
          className={`min-h-10 rounded-full px-4 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${tab === "reservations" ? "bg-surface text-ink shadow-sm ring-1 ring-line" : "text-muted hover:text-ink"}`}
        >
          {t("reservations.title")}
        </button>
        <button
          type="button"
          aria-pressed={tab === "website-requests"}
          onClick={() => setTab("website-requests")}
          className={`inline-flex min-h-10 items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${tab === "website-requests" ? "bg-surface text-ink shadow-sm ring-1 ring-line" : "text-muted hover:text-ink"}`}
        >
          Website requests
          {(bookingRequests.data ?? []).filter((r) => ["received", "under_review", "awaiting_deposit"].includes(r.request_status)).length > 0 && (
            <span className="inline-flex min-w-5 items-center justify-center rounded-full bg-brand-soft px-1.5 py-0.5 text-xs font-semibold text-brand-strong">
              {(bookingRequests.data ?? []).filter((r) => ["received", "under_review", "awaiting_deposit"].includes(r.request_status)).length}
            </span>
          )}
        </button>
      </div>

      {tab === "reservations" && !reservations.error && (() => {
        const today = todayIso();
        const rows = reservations.data ?? [];
        const arrivals = rows.filter((r) => r.check_in_date === today && ["tentative", "confirmed"].includes(r.status_code)).length;
        const departures = rows.filter((r) => r.check_out_date === today && r.status_code === "checked_in").length;
        const inHouse = rows.filter((r) => r.status_code === "checked_in").length;
        return (
          <div className="mb-4 flex flex-wrap gap-2">
            <span className="inline-flex items-center rounded-full border border-line bg-surface px-3 py-1.5 text-xs font-medium text-muted">Today: <span className="ml-1 font-semibold text-ink">{arrivals} arrivals</span></span>
            <span className="inline-flex items-center rounded-full border border-line bg-surface px-3 py-1.5 text-xs font-medium text-muted"><span className="font-semibold text-ink">{departures} departures</span></span>
            <span className="inline-flex items-center rounded-full border border-line bg-surface px-3 py-1.5 text-xs font-medium text-muted"><span className="font-semibold text-ink">{inHouse} in-house</span></span>
          </div>
        );
      })()}

      {tab === "website-requests" ? (
        <WebsiteRequestsPanel token={token} />
      ) : null}

      {tab !== "reservations" ? null : (
      <>


      <Modal
        open={guestModalOpen}
        onClose={() => setGuestModalOpen(false)}
        title="Quick add guest"
        footer={
          <>
            <Button variant="secondary" onClick={() => setGuestModalOpen(false)}>Cancel</Button>
            <Button
              onClick={() => createGuest.mutate()}
              disabled={createGuest.isPending || (newGuest.guest_type === "company" ? !newGuest.company_name.trim() : (!newGuest.first_name.trim() || !newGuest.last_name.trim()))}
            >
              {createGuest.isPending ? "Saving..." : "Create guest"}
            </Button>
          </>
        }
      >
        <div className="grid gap-3">
          <Field label="Guest type">
            <Select value={newGuest.guest_type} onChange={(e) => setNewGuest({ ...newGuest, guest_type: e.target.value as "individual" | "company" })}>
              <option value="individual">Individual</option>
              <option value="company">Company</option>
            </Select>
          </Field>
          {newGuest.guest_type === "company" ? (
            <Field label="Company name">
              <Input value={newGuest.company_name} onChange={(e) => setNewGuest({ ...newGuest, company_name: e.target.value })} placeholder="Company name" />
            </Field>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="First name">
                <Input value={newGuest.first_name} onChange={(e) => setNewGuest({ ...newGuest, first_name: e.target.value })} placeholder="First name" />
              </Field>
              <Field label="Last name">
                <Input value={newGuest.last_name} onChange={(e) => setNewGuest({ ...newGuest, last_name: e.target.value })} placeholder="Last name" />
              </Field>
            </div>
          )}
          <Field label="Email (optional)">
            <Input type="email" value={newGuest.email} onChange={(e) => setNewGuest({ ...newGuest, email: e.target.value })} placeholder="guest@example.com" />
          </Field>
          <Field label="Phone (optional)">
            <Input value={newGuest.phone} onChange={(e) => setNewGuest({ ...newGuest, phone: e.target.value })} placeholder="+94..." />
          </Field>
          <p className="text-xs text-muted">After saving, the guest will be selected automatically in this booking form.</p>
          {createGuest.error && <InlineError error={createGuest.error} />}
        </div>
      </Modal>

      {/* Fast path for a new booking: a three-step wizard, bottom sheet on mobile. */}
      <Modal
        open={quickOpen}
        onClose={closeQuick}
        title={t("reservations.quickTitle")}
        placement="bottom"
        footer={
          quickCreate.isSuccess ? undefined : (
            <>
              {quickStep > 0 && (
                <Button variant="secondary" onClick={() => setQuickStep((step) => step - 1)}>
                  {t("reservations.back")}
                </Button>
              )}
              {quickStep < quickSteps.length - 1 ? (
                <Button disabled={!quickSteps[quickStep].valid} onClick={() => setQuickStep((step) => step + 1)}>
                  {t("reservations.next")}
                </Button>
              ) : (
                <Button disabled={!quickReady || quickCreate.isPending} onClick={() => quickCreate.mutate()}>
                  {quickCreate.isPending ? t("reservations.creating") : t("reservations.create")}
                </Button>
              )}
            </>
          )
        }
      >
        {quickCreate.isSuccess ? (
          <div className="grid justify-items-center gap-3 py-4 text-center">
            <span className="grid h-12 w-12 place-items-center rounded-full bg-brand-soft text-brand-strong">
              <Check size={22} aria-hidden="true" />
            </span>
            <div className="grid gap-1">
              <p className="type-heading text-ink">{t("reservations.quickSuccessTitle")}</p>
              <p className="text-sm text-muted">
                {t("reservations.quickSuccessBody", { code: quickCreate.data.code })}
              </p>
            </div>
            <div className="flex flex-wrap justify-center gap-2">
              <Button variant="secondary" onClick={createAnother}>
                {t("reservations.quickAnother")}
              </Button>
              <Button onClick={closeQuick}>{t("reservations.quickDone")}</Button>
            </div>
          </div>
        ) : (
          <div className="grid gap-3">
            <div className="flex items-center justify-between text-xs text-muted">
              <span className="font-medium text-ink">{quickSteps[quickStep].title}</span>
              <span>{t("reservations.stepOf", { step: quickStep + 1, total: quickSteps.length })}</span>
            </div>
            <div aria-hidden="true" className="h-1 overflow-hidden rounded-full bg-canvas">
              <div
                className="h-full rounded-full bg-brand transition-all duration-300"
                style={{ width: `${((quickStep + 1) / quickSteps.length) * 100}%` }}
              />
            </div>
            {quickStep === 0 && (
              <>
                <Field label={t("reservations.property")}>
                  <Combobox
                    id="quick-property"
                    placeholder={t("reservations.searchProperties")}
                    options={(properties.data ?? []).map((row) => ({
                      value: row.id,
                      label: `${row.code} - ${row.name}`,
                    }))}
                    value={quick.property_id}
                    onChange={(value) => setQuick({ ...quick, property_id: value, accommodation_category_id: "" })}
                    emptyMessage="No properties found."
                    emptyAction={<a href="#properties" className="font-medium text-brand-strong underline">Create a property</a>}
                  />
                </Field>
                <Field label={t("reservations.guestProfile")}>
                  <Combobox
                    id="quick-guest"
                    placeholder={t("reservations.searchGuests")}
                    options={(guests.data ?? []).map((row) => ({ value: row.id, label: row.name }))}
                    value={quick.guest_profile_id}
                    onChange={(value) => setQuick({ ...quick, guest_profile_id: value })}
                    emptyMessage="No guests found."
                    emptyAction={<a href="#guests" className="font-medium text-brand-strong underline">Create a guest</a>}
                  />
                </Field>
                <button
                  type="button"
                  onClick={() => setGuestModalOpen(true)}
                  className="inline-flex min-h-10 items-center justify-self-start rounded-control px-2 text-xs font-medium text-brand-strong underline-offset-2 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                >
                  + {t("reservations.newGuest")}
                </button>
              </>
            )}
            {quickStep === 1 && (
              <>
                <Field label={t("reservations.category")}>
                  <Select
                    value={quick.accommodation_category_id}
                    onChange={(e) => setQuick({ ...quick, accommodation_category_id: e.target.value })}
                    disabled={!quick.property_id}
                  >
                    <option value="">{quick.property_id ? t("reservations.selectCategory") : "Select a property first"}</option>
                    {quickPropertyCategories.map((row) => (
                      <option key={row.id} value={row.id}>
                        {row.code} - {row.name}
                      </option>
                    ))}
                  </Select>
                </Field>
                {quick.property_id && categories.data && quickPropertyCategories.length === 0 && !categories.error && (
                  <p className="text-xs text-muted">
                    No room categories are configured for this property. <a href="#properties?tab=room-categories" className="font-medium text-brand-strong underline">Open Properties setup</a> (create room categories and rooms first).
                  </p>
                )}
                {categories.error && <InlineError error={categories.error} onRetry={() => void categories.refetch()} />}
                <div className="grid gap-3 sm:grid-cols-2">
                  <Field label={t("reservations.checkIn")}>
                    <Input
                      type="date"
                      value={quick.check_in_date}
                      onChange={(e) => setQuick({ ...quick, check_in_date: e.target.value })}
                    />
                  </Field>
                  <Field label={t("reservations.checkOut")}>
                    <Input
                      type="date"
                      value={quick.check_out_date}
                      onChange={(e) => setQuick({ ...quick, check_out_date: e.target.value })}
                    />
                  </Field>
                </div>
              </>
            )}
            {quickStep === 2 && (
              <div className="grid gap-2">
              {quickCreate.error && <InlineError error={quickCreate.error} />}
              <dl className="grid gap-2 rounded-card border border-line bg-canvas/40 p-3 text-sm">
                {quickReview.map(([label, value]) => (
                  <div key={label} className="flex items-start justify-between gap-3">
                    <dt className="text-muted">{label}</dt>
                    <dd className="text-right font-medium text-ink">{value}</dd>
                  </div>
                ))}
              </dl>
              </div>
            )}
          </div>
        )}
      </Modal>
      {reservations.error ? (
        <ErrorState
          message={reservations.error.message}
          onRetry={() => void reservations.refetch()}
          requestId={requestIdOf(reservations.error)}
        />
      ) : (
        <>
        <StatusLegend statuses={["tentative", "confirmed", "checked_in", "checked_out", "cancelled", "no_show"]} />
        <DataTable
          storageKey="reservations-table"
          stickyFirstColumn
          caption={t("reservations.caption")}
          columns={[
            {
              key: "code",
              header: t("reservations.code"),
              sortable: true,
              render: (row) => <CopyText value={row.code} />,
            },
            {
              key: "guest_name",
              header: "Guest",
              sortable: true,
              render: (row) => row.guest_name || "—",
            },
            {
              key: "guests",
              header: "Guests",
              render: (row) => `${row.adults ?? 1}A${(row.children ?? 0) > 0 ? ` / ${row.children}C` : ""}`,
              csv: (row) => `${row.adults ?? 1} adults, ${row.children ?? 0} children`,
            },
            {
              key: "status_code",
              header: t("common.status"),
              sortable: true,
              render: (row) => <StatusBadge status={row.status_code} />,
            },
            { key: "check_in_date", header: t("reservations.checkIn"), sortable: true, render: (row) => formatDate(row.check_in_date) },
            { key: "check_out_date", header: t("reservations.checkOut"), sortable: true, render: (row) => formatDate(row.check_out_date) },
            {
              key: "total_amount",
              header: t("common.total"),
              sortable: true,
              render: (row) => formatMoney(row.total_amount),
              csv: (row) => row.total_amount,
            },
          ]}
          rows={reservations.data ?? []}
          rowKey={(row) => row.id}
          loading={reservations.isLoading}
          searchable
          searchText={(row) => `${row.code} ${row.status_code} ${row.guest_name ?? ""} ${row.property_name ?? ""} ${row.adults ?? 1} ${row.children ?? 0}`}
          filters={[
            {
              key: "status_code",
              label: t("common.status"),
              options: [
                { value: "tentative", label: t("reservations.statusTentative") },
                { value: "confirmed", label: t("reservations.statusConfirmed") },
                { value: "checked_in", label: t("reservations.statusCheckedIn") },
                { value: "checked_out", label: t("reservations.statusCheckedOut") },
                { value: "cancelled", label: t("reservations.statusCancelled") },
                { value: "no_show", label: t("reservations.statusNoShow") },
              ],
            },
            {
              key: "quick",
              label: t("reservations.quickFilters"),
              options: [
                {
                  value: "today",
                  label: t("reservations.filterToday"),
                  match: (row) => {
                    const today = todayIso();
                    return row.check_in_date <= today && row.check_out_date > today;
                  },
                },
                {
                  value: "week",
                  label: t("reservations.filterWeek"),
                  match: (row) => {
                    const today = todayIso();
                    const week = addDaysIso(7);
                    return row.check_in_date >= today && row.check_in_date <= week;
                  },
                },
                {
                  value: "attention",
                  label: t("reservations.filterAttention"),
                  match: (row) => ["tentative", "no_show"].includes(row.status_code),
                },
              ],
            },
          ]}
          emptyTitle={t("reservations.emptyTitle")}
          emptyDescription={t("reservations.emptyDescription")}
          emptyAction={
            <Button
              variant="secondary"
              onClick={() =>
                document.getElementById("new-reservation")?.scrollIntoView({ behavior: "smooth", block: "start" })
              }
            >
              {t("reservations.newReservation")}
            </Button>
          }
          onRowClick={openReservation}
          rowStyle={(row) =>
            transitioningId === row.id && selectedId !== row.id
              ? { viewTransitionName: "reservation-detail" }
              : undefined
          }
        />
        </>
      )}
      <Drawer open={selectedId !== null} onClose={() => { setSelectedId(null); setReservationParam(""); }} title={t("reservations.drawerTitle")}>
        <div className="mb-3 flex justify-end">
          <Button variant="secondary" className="no-print" onClick={print} disabled={!detail.data}>
            <Printer size={14} aria-hidden="true" /> {t("reservations.print")}
          </Button>
        </div>
        <div style={{ viewTransitionName: transitioningId ? "reservation-detail" : undefined }}>
          {detail.isLoading && <DetailSkeleton rows={6} />}
          {detail.error && (
            <ErrorState
              message={detail.error.message}
              onRetry={() => void detail.refetch()}
              requestId={requestIdOf(detail.error)}
            />
          )}
          {detail.data && (
            <dl className="grid gap-2">
              <div className="flex justify-between gap-4">
                <dt className="text-muted">{t("reservations.code")}</dt>
                <dd><CopyText value={detail.data.code} /></dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">Guest</dt>
                <dd className="text-right font-medium text-ink">
                  <div>{detail.data.guest_name || "—"}</div>
                  {(detail.data.guest_email || detail.data.guest_phone) && (
                    <div className="mt-0.5 text-xs font-normal text-muted">
                      {[detail.data.guest_email, detail.data.guest_phone].filter(Boolean).join(" · ")}
                    </div>
                  )}
                </dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">Property</dt>
                <dd className="text-right">{detail.data.property_name || detail.data.property_code || "—"}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">{t("common.status")}</dt>
                <dd>
                  <StatusBadge status={detail.data.status_code} />
                </dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">{t("reservations.checkIn")}</dt>
                <dd>{formatDate(detail.data.check_in_date)}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">{t("reservations.checkOut")}</dt>
                <dd>{formatDate(detail.data.check_out_date)}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">{t("reservations.detailUnit")}</dt>
                <dd>{detail.data.accommodation_unit_name || unitLabel(detail.data.accommodation_unit_id)}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">Guests</dt>
                <dd>{detail.data.adults ?? 1} adult{(detail.data.adults ?? 1) === 1 ? "" : "s"}{(detail.data.children ?? 0) > 0 ? `, ${detail.data.children} child${detail.data.children === 1 ? "" : "ren"}` : ""}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="text-muted">{t("common.total")}</dt>
                <dd>{formatMoney(detail.data.total_amount)}</dd>
              </div>
            </dl>
          )}
          {detail.data && ["checked_in", "checked_out", "confirmed"].includes(detail.data.status_code) && (
            <div className="mt-3">
              <a href="#folio" className="text-sm font-medium text-brand-strong underline">Open Folio</a>
            </div>
          )}
          {detail.data && (
            <div className="mt-4 grid gap-2">
              {(ACTIONS[detail.data.status_code] ?? []).length > 0 && <p className="text-xs font-medium uppercase tracking-wide text-muted">Next actions</p>}
              <div className="flex flex-wrap gap-2">
                {(ACTIONS[detail.data.status_code] ?? []).map((item) => (
                  <Button
                    key={item.action}
                    variant="secondary"
                    disabled={action.isPending}
                    onClick={() => {
                      if (item.action === "cancel" || item.action === "no-show" || item.action === "check-out") {
                        setConfirmAction(item.action);
                      } else {
                        action.mutate(item.action);
                      }
                    }}
                  >
                    {item.label}
                  </Button>
                ))}
              </div>
              {action.error && <InlineError error={action.error} />}
              {detail.data.status_code === "confirmed" || detail.data.status_code === "checked_in" ? (
                <div className="mt-3 grid gap-2 rounded-card border border-line bg-canvas p-3">
                  <Field label={t("reservations.changeUnit")}>
                    <Select value={roomChangeUnit || detail.data.accommodation_unit_id || ""} onChange={(event) => setRoomChangeUnit(event.target.value)}>
                      <option value="">{t("reservations.noUnit")}</option>
                      {(units.data ?? [])
                        .filter((unit) => !detail.data?.property_id || unit.property_id === detail.data.property_id)
                        .map((unit) => (
                          <option key={unit.id} value={unit.id}>{unit.code}{unit.name ? ` - ${unit.name}` : ""}</option>
                        ))}
                    </Select>
                  </Field>
                  {(() => {
                    const unitId = roomChangeUnit || detail.data.accommodation_unit_id || "";
                    if (!unitId) return null;
                    const conflict = (reservations.data ?? []).find((r) =>
                      r.id !== detail.data.id &&
                      r.accommodation_unit_id === unitId &&
                      !["cancelled", "no_show", "checked_out"].includes(r.status_code) &&
                      r.check_in_date < detail.data.check_out_date &&
                      r.check_out_date > detail.data.check_in_date,
                    );
                    if (!conflict) return null;
                    return <p className="rounded-control border border-warning/30 bg-warning/10 px-3 py-2 text-xs text-warning">Room conflict: {conflict.code}{conflict.guest_name ? ` · ${conflict.guest_name}` : ""} ({conflict.check_in_date} → {conflict.check_out_date}). Choose another room.</p>;
                  })()}
                  <Button
                    variant="secondary"
                    disabled={roomChange.isPending}
                    onClick={() => roomChange.mutate(roomChangeUnit || detail.data.accommodation_unit_id || "")}
                  >
                    {roomChange.isPending ? t("common.loading") : t("reservations.changeUnit")}
                  </Button>
                  {roomChange.error && <InlineError error={roomChange.error} />}
                </div>
              ) : null}
            </div>
          )}
          <div className="mt-6">
            <h2 className="mb-2 text-base font-semibold text-ink">{t("reservations.history")}</h2>
            {history.error && <InlineError error={history.error} onRetry={() => void history.refetch()} />}
            <ol className="relative grid gap-3 border-l border-line pl-4">
              {(history.data ?? []).map((row) => (
                <li key={row.id} className="relative">
                  <span className="absolute -left-[21px] top-1.5 h-2 w-2 rounded-full bg-brand" aria-hidden="true" />
                  <p className="text-sm font-medium capitalize">{row.change_type.replaceAll("_", " ")}</p>
                  <p className="text-xs text-muted">
                    {formatDateTime(row.changed_at)} · {row.old_status_code ?? "—"} → {row.new_status_code ?? "—"}
                  </p>
                  {row.reason && <p className="text-xs text-muted">{row.reason}</p>}
                </li>
              ))}
            </ol>
          </div>
        </div>
      </Drawer>

      {printing && detail.data && (
        <PrintSection
          onClose={closePrint}
          title={t("reservations.printTitle", { code: detail.data.code })}
          subtitle="Reservation confirmation"
          meta={[
            { label: "Reservation", value: detail.data.code },
            { label: "Guest", value: detail.data.guest_name || "—" },
            { label: "Property", value: detail.data.property_name || detail.data.property_code || "—" },
            { label: t("reservations.detailUnit"), value: unitLabel(detail.data.accommodation_unit_id) },
            { label: t("common.status"), value: detail.data.status_code.replaceAll("_", " ") },
            { label: t("common.total"), value: formatMoney(detail.data.total_amount) },
          ]}
          footer={<span>Reservation record</span>}
        >
          <div className="overflow-x-auto rounded-xl border border-line">
            <table className="w-full border-collapse text-xs sm:text-sm">
              <tbody>
                {(
                  [
                    ["Reservation", detail.data.code],
                    ["Guest", detail.data.guest_name || "—"],
                    ["Email", detail.data.guest_email || "—"],
                    ["Phone", detail.data.guest_phone || "—"],
                    ["Property", detail.data.property_name || detail.data.property_code || "—"],
                    [t("reservations.detailUnit"), unitLabel(detail.data.accommodation_unit_id)],
                    [t("common.status"), detail.data.status_code.replaceAll("_", " ")],
                    [t("reservations.checkIn"), formatDate(detail.data.check_in_date)],
                    [t("reservations.checkOut"), formatDate(detail.data.check_out_date)],
                    [t("common.total"), formatMoney(detail.data.total_amount)],
                  ] as [string, string][]
                ).map(([label, value], index) => (
                  <tr key={label} className={index % 2 === 0 ? "bg-white" : "bg-canvas/30"}>
                    <th className="w-auto border-b border-line px-2.5 py-3 text-left text-xs font-semibold uppercase tracking-[0.08em] text-muted sm:w-40 sm:px-4">
                      {label}
                    </th>
                    <td className="border-b border-line px-2.5 py-3 font-medium text-ink sm:px-4">{value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </PrintSection>
      )}

      <ConfirmDialog
        open={confirmAction !== null}
        title={t("reservations.confirmActionTitle", {
          action:
            confirmAction === "cancel"
              ? t("reservations.actionCancel")
              : confirmAction === "no-show"
                ? t("reservations.actionNoShow")
                : t("reservations.actionCheckOut"),
          code: detail.data?.code ?? "",
        })}
        description={
          confirmAction === "cancel"
            ? t("reservations.confirmCancelDescription")
            : confirmAction === "no-show"
              ? t("reservations.confirmNoShowDescription")
              : t("reservations.confirmCheckOutDescription")
        }
        confirmLabel={t("reservations.confirmActionButton")}
        confirmVariant="danger"
        busy={action.isPending}
        onCancel={() => setConfirmAction(null)}
        onConfirm={() => {
          if (confirmAction) {
            action.mutate(confirmAction, { onSettled: () => setConfirmAction(null) });
          }
        }}
      />

      <h2 id="new-reservation" className="mb-2 mt-8 scroll-mt-24 text-base font-semibold text-ink">
        New reservation
      </h2>
      <form onSubmit={handleSubmit((values) => create.mutate(values))} className="grid max-w-xl gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <nav aria-label={t("reservations.formSections")} className="flex flex-wrap items-center gap-1.5">
            {(
              [
                ["details", t("reservations.sectionDetails")],
                ["stay", t("reservations.sectionStay")],
                ["pricing", t("reservations.sectionPricing")],
              ] as const
            ).map(([sectionId, label]) => (
              <button
                key={sectionId}
                type="button"
                onClick={() =>
                  document
                    .getElementById(`reservation-${sectionId}`)
                    ?.scrollIntoView({ behavior: "smooth", block: "start" })
                }
                className="inline-flex min-h-10 items-center rounded-full border border-line bg-surface px-3 text-xs font-medium text-muted transition-colors hover:border-brand/40 hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
              >
                {label}
              </button>
            ))}
          </nav>
          {isDirty && <SavedAgo at={draftSavedAt} />}
        </div>
        {isSubmitted && (
          <FormErrorSummary
            errors={errors as Record<string, { message?: string } | undefined>}
            labels={{
              property_id: "Property",
              guest_profile_id: "Guest profile",
              accommodation_category_id: "Category",
              accommodation_unit_id: "Unit",
              status_code: "Status",
              check_in_date: "Check-in",
              check_out_date: "Check-out",
              base_amount: "Base amount",
            }}
            onJump={(name) => setFocus(name as keyof FormValues)}
          />
        )}
        <div id="reservation-details" className="grid scroll-mt-24 gap-3">
          {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
          {guests.error && <InlineError error={guests.error} onRetry={() => void guests.refetch()} />}
          <Field label={t("reservations.property")} error={errors.property_id?.message}>
            <Combobox
              id="property"
              placeholder={t("reservations.searchProperties")}
              options={(properties.data ?? []).map((row) => ({ value: row.id, label: `${row.code} - ${row.name}` }))}
              value={watch("property_id")}
              onChange={(value) => setValue("property_id", value, { shouldValidate: true })}
              emptyMessage="No properties found."
              emptyAction={properties.error ? undefined : <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a>}
            />
          </Field>
          <Field label={t("reservations.guestProfile")} error={errors.guest_profile_id?.message}>
            <Combobox
              id="guest"
              placeholder={t("reservations.searchGuests")}
              options={(guests.data ?? []).map((row) => ({ value: row.id, label: row.name }))}
              value={watch("guest_profile_id")}
              onChange={(value) => setValue("guest_profile_id", value, { shouldValidate: true })}
              emptyMessage="No guests found."
              emptyAction={<button type="button" onClick={() => setGuestModalOpen(true)} className="font-medium text-brand-strong underline">Create a guest</button>}
            />
          </Field>
          <button
            type="button"
            onClick={() => setGuestModalOpen(true)}
            className="inline-flex min-h-10 items-center justify-self-start rounded-control px-2 text-xs font-medium text-brand-strong underline-offset-2 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
          >
            + {t("reservations.newGuest")}
          </button>
          <Field label={t("reservations.category")} error={errors.accommodation_category_id?.message}>
            <Select {...register("accommodation_category_id")} disabled={!watch("property_id")}>
              <option value="">{watch("property_id") ? t("reservations.selectCategory") : "Select a property first"}</option>
              {selectedPropertyCategories.map((row) => (
                <option key={row.id} value={row.id}>
                  {row.code} - {row.name}
                </option>
              ))}
            </Select>
          </Field>
          {categories.error && <InlineError error={categories.error} onRetry={() => void categories.refetch()} />}
          {units.error && <InlineError error={units.error} onRetry={() => void units.refetch()} />}
          {watch("property_id") && categories.data && selectedPropertyCategories.length === 0 && !categories.error && (
            <p className="text-xs text-muted">
              No room categories are configured for this property. <a href="#properties?tab=room-categories" className="font-medium text-brand-strong underline">Open Properties setup</a> (create room categories and rooms first).
            </p>
          )}
          <Field label={t("reservations.unitOptional")} error={errors.accommodation_unit_id?.message}>
            <Select {...register("accommodation_unit_id")} disabled={!watch("property_id")}>
              <option value="">{watch("property_id") ? t("reservations.noUnit") : "Select a property first"}</option>
              {selectedPropertyUnits
                .filter(
                  (row) =>
                    !watch("accommodation_category_id") ||
                    row.accommodation_category_id === watch("accommodation_category_id"),
                )
                .map((row) => (
                  <option key={row.id} value={row.id}>
                    {row.code}
                    {row.name ? ` - ${row.name}` : ""}
                  </option>
                ))}
            </Select>
          </Field>
          {watch("property_id") && units.data && selectedPropertyUnits.length === 0 && !units.error && (
            <p className="text-xs text-muted">
              No rooms are configured for this property. <a href="#properties?tab=rooms" className="font-medium text-brand-strong underline">Open Properties setup</a> (create rooms first).
            </p>
          )}
          {(() => {
            const unitId = watch("accommodation_unit_id");
            const checkIn = watch("check_in_date");
            const checkOut = watch("check_out_date");
            if (!unitId || !checkIn || !checkOut || checkOut <= checkIn) return null;
            const conflict = (reservations.data ?? []).find((r) =>
              r.accommodation_unit_id === unitId &&
              !["cancelled", "no_show", "checked_out"].includes(r.status_code) &&
              r.check_in_date < checkOut &&
              r.check_out_date > checkIn,
            );
            if (!conflict) return null;
            return (
              <p className="rounded-control border border-warning/30 bg-warning/10 px-3 py-2 text-xs text-warning">
                This room already has a reservation ({conflict.code}{conflict.guest_name ? ` · ${conflict.guest_name}` : ""}, {conflict.check_in_date} → {conflict.check_out_date}). Choose another room or adjust dates.
              </p>
            );
          })()}
        </div>
        <div id="reservation-stay" className="grid scroll-mt-24 gap-3">
          <Field label={t("common.status")} error={errors.status_code?.message}>
            <Select {...register("status_code")}>
              <option value="tentative">{t("reservations.statusTentative")}</option>
              <option value="confirmed">{t("reservations.statusConfirmed")}</option>
            </Select>
          </Field>
          <Field label={t("reservations.checkIn")} error={errors.check_in_date?.message}>
            <Input type="date" {...register("check_in_date")} />
          </Field>
          <Field label={t("reservations.checkOut")} error={errors.check_out_date?.message}>
            <Input type="date" {...register("check_out_date")} />
          </Field>
        </div>
        <div id="reservation-pricing" className="grid scroll-mt-24 gap-3">
          <Field label={t("reservations.baseAmount")} error={errors.base_amount?.message}>
            <Controller
              control={control}
              name="base_amount"
              render={({ field }) => <MoneyInput value={field.value} onChange={field.onChange} />}
            />
            <span className="flex min-h-5 items-center gap-1.5 text-sm">
              {quote.isFetching && (
                <>
                  <Loader2 size={14} className="animate-spin text-muted" aria-hidden="true" />
                  <span className="text-muted">{t("reservations.checkingRate")}</span>
                </>
              )}
              {quote.data && !quote.isFetching && (
                <span className="text-muted">
                  {quote.data.nights} nights × {formatMoney(quote.data.nightly_amount)} ={" "}
                  <span className="font-medium text-ink">{formatMoney(quote.data.total)}</span>
                </span>
              )}
              {quote.error && <InlineError error={quote.error} />}
            </span>
          </Field>
        </div>
        <div className="sticky bottom-16 z-10 -mx-1 flex bg-surface/95 py-2 backdrop-blur sm:static sm:bg-transparent sm:backdrop-blur-none">
          <SubmitButton
            type="submit"
            pending={create.isPending}
            success={createdFlash}
            disabled={!isValid}
            className="w-40"
          >
            {createdFlash
              ? t("reservations.createdShort", { fallback: "Created" })
              : create.isPending
                ? t("reservations.creating")
                : t("reservations.create")}
          </SubmitButton>
        </div>
        {create.error && <InlineError error={create.error} />}
      </form>
      </>
      )}
    </section>
  );
}

function SavedAgo({ at }: { at: number | null }) {
  const [, tick] = useState(0);
  useEffect(() => {
    const interval = setInterval(() => tick((value) => value + 1), 10_000);
    return () => clearInterval(interval);
  }, []);
  if (!at) {
    return null;
  }
  const seconds = Math.max(0, Math.round((Date.now() - at) / 1000));
  return (
    <span aria-live="polite" className="ml-auto text-xs text-muted">
      {seconds < 5 ? t("reservations.savedJustNow") : t("reservations.savedAgo", { seconds })}
    </span>
  );
}
