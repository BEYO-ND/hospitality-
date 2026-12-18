import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  createReservation,
  getReservation,
  getReservationHistory,
  listAccommodationCategories,
  listAccommodationUnits,
  listGuestProfiles,
  listProperties,
  listReservations,
  quoteRate,
  reservationAction,
  type ReservationActionName,
} from "../api";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Combobox } from "../components/ui/combobox";
import { DataTable } from "../components/ui/data-table";
import { CopyButton } from "../components/ui/copy-button";
import { Drawer } from "../components/ui/drawer";
import { toast } from "../components/ui/toast";
import { Skeleton } from "../components/ui/skeleton";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { ErrorState } from "../components/feedback/error-state";
import { formatDateTime, formatMoney, normalizeAmount } from "../lib/format";

interface Props {
  token: string;
  defaultPropertyId?: string;
}

const schema = z.object({
  property_id: z.string().uuid("Property ID must be a UUID"),
  guest_profile_id: z.string().uuid("Guest profile ID must be a UUID"),
  accommodation_category_id: z.string().uuid("Category ID must be a UUID"),
  accommodation_unit_id: z.string().uuid("Unit ID must be a UUID").or(z.literal("")),
  status_code: z.enum(["tentative", "confirmed"]),
  check_in_date: z.string().min(1, "Required"),
  check_out_date: z.string().min(1, "Required"),
  base_amount: z.string().regex(/^\d+(\.\d+)?$/, "Use a non-negative number"),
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

const ACTIONS: Record<string, { label: string; action: ReservationActionName }[]> = {
  tentative: [
    { label: "Confirm", action: "confirm" },
    { label: "Cancel", action: "cancel" },
    { label: "No-show", action: "no-show" },
  ],
  confirmed: [
    { label: "Check in", action: "check-in" },
    { label: "Cancel", action: "cancel" },
    { label: "No-show", action: "no-show" },
  ],
  checked_in: [{ label: "Check out", action: "check-out" }],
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
  const [draft] = useState(readDraft);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const reservations = useQuery({ queryKey: ["reservations"], queryFn: () => listReservations(token) });
  const guests = useQuery({ queryKey: ["guest-profiles"], queryFn: () => listGuestProfiles(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const action = useMutation({
    mutationFn: (name: ReservationActionName) => reservationAction(token, selectedId!, name),
    onSuccess: () => {
      toast("Reservation updated", "success");
      void queryClient.invalidateQueries({ queryKey: ["reservation", selectedId] });
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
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
  const {
    register,
    handleSubmit,
    reset,
    setValue,
    watch,
    formState: { errors, isDirty, isValid },
  } = useForm<FormValues>({
    mode: "onChange",
    resolver: zodResolver(schema),
    defaultValues: {
      ...defaults,
      ...(draft ?? {}),
      property_id: draft?.property_id ?? defaultPropertyId ?? "",
    },
  });
  const watched = watch();
  const serialized = JSON.stringify(watched);

  useEffect(() => {
    const timeout = setTimeout(() => localStorage.setItem(DRAFT_KEY, serialized), 400);
    return () => clearTimeout(timeout);
  }, [serialized]);

  useEffect(() => {
    if (!isDirty) {
      return;
    }
    const handler = (event: BeforeUnloadEvent) => {
      event.preventDefault();
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [isDirty]);
  const quote = useMutation({
    mutationFn: () =>
      quoteRate(token, {
        property_id: watch("property_id"),
        accommodation_category_id: watch("accommodation_category_id"),
        check_in: watch("check_in_date"),
        check_out: watch("check_out_date"),
      }),
    onSuccess: (data) => setValue("base_amount", data.total),
  });
  const create = useMutation({
    mutationFn: (values: FormValues) =>
      createReservation(token, {
        ...values,
        base_amount: normalizeAmount(values.base_amount),
        accommodation_unit_id: values.accommodation_unit_id || undefined,
      }),
    onSuccess: () => {
      localStorage.removeItem(DRAFT_KEY);
      reset({ ...defaults, property_id: defaultPropertyId ?? "" });
      toast("Reservation created", "success");
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  return (
    <section>
      <h2 className="mb-2 text-lg font-semibold">Reservations</h2>
      {reservations.error ? (
        <ErrorState message={reservations.error.message} onRetry={() => void reservations.refetch()} />
      ) : (
        <DataTable
          columns={[
            {
              key: "code",
              header: "Code",
              sortable: true,
              render: (row) => <span className="font-mono">{row.code}</span>,
            },
            {
              key: "status_code",
              header: "Status",
              sortable: true,
              render: (row) => <StatusBadge status={row.status_code} />,
            },
            { key: "check_in_date", header: "Check-in", sortable: true },
            { key: "check_out_date", header: "Check-out", sortable: true },
            {
              key: "total_amount",
              header: "Total",
              sortable: true,
              render: (row) => formatMoney(row.total_amount),
              csv: (row) => row.total_amount,
            },
          ]}
          rows={reservations.data ?? []}
          rowKey={(row) => row.id}
          loading={reservations.isLoading}
          searchable
          searchText={(row) => `${row.code} ${row.status_code}`}
          filters={[
            {
              key: "status_code",
              label: "Status",
              options: [
                { value: "tentative", label: "Tentative" },
                { value: "confirmed", label: "Confirmed" },
                { value: "checked_in", label: "Checked in" },
                { value: "checked_out", label: "Checked out" },
                { value: "cancelled", label: "Cancelled" },
                { value: "no_show", label: "No show" },
              ],
            },
          ]}
          emptyTitle="No reservations yet"
          emptyDescription="Create the first reservation with the form below."
          onRowClick={(row) => setSelectedId(row.id)}
        />
      )}
      <Drawer open={selectedId !== null} onClose={() => setSelectedId(null)} title="Reservation">
        {detail.isLoading && <Skeleton className="h-24 w-full" />}
        {detail.error && <ErrorState message={detail.error.message} onRetry={() => void detail.refetch()} />}
        {detail.data && (
          <dl className="grid gap-2">
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Code</dt>
              <dd className="font-mono">{detail.data.code}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Status</dt>
              <dd>
                <StatusBadge status={detail.data.status_code} />
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Check-in</dt>
              <dd>{detail.data.check_in_date}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Check-out</dt>
              <dd>{detail.data.check_out_date}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Unit</dt>
              <dd className="flex items-center gap-1 font-mono text-xs">
                {detail.data.accommodation_unit_id ?? "unassigned"}{" "}
                {detail.data.accommodation_unit_id && (
                  <CopyButton value={detail.data.accommodation_unit_id} label="unit id" />
                )}
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Total</dt>
              <dd>{formatMoney(detail.data.total_amount)}</dd>
            </div>
          </dl>
        )}
        {detail.data && (
          <div className="mt-4 grid gap-2">
            <div className="flex flex-wrap gap-2">
              {(ACTIONS[detail.data.status_code] ?? []).map((item) => (
                <Button
                  key={item.action}
                  variant="secondary"
                  disabled={action.isPending}
                  onClick={() => action.mutate(item.action)}
                >
                  {item.label}
                </Button>
              ))}
            </div>
            {action.error && <p className="text-sm text-danger">{action.error.message}</p>}
          </div>
        )}
        <div className="mt-6">
          <h3 className="mb-2 text-base font-semibold">History</h3>
          {history.error && <p className="text-sm text-danger">{history.error.message}</p>}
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
      </Drawer>

      <h3 className="mb-2 text-base font-semibold">New reservation</h3>
      <form onSubmit={handleSubmit((values) => create.mutate(values))} className="grid max-w-xl gap-3">
        <Field label="Property" error={errors.property_id?.message}>
          <Combobox
            id="property"
            placeholder="Search properties..."
            options={(properties.data ?? []).map((row) => ({ value: row.id, label: `${row.code} - ${row.name}` }))}
            value={watch("property_id")}
            onChange={(value) => setValue("property_id", value, { shouldValidate: true })}
          />
        </Field>
        <Field label="Guest profile" error={errors.guest_profile_id?.message}>
          <Combobox
            id="guest"
            placeholder="Search guests..."
            options={(guests.data ?? []).map((row) => ({ value: row.id, label: row.name }))}
            value={watch("guest_profile_id")}
            onChange={(value) => setValue("guest_profile_id", value, { shouldValidate: true })}
          />
        </Field>
        <Field label="Category" error={errors.accommodation_category_id?.message}>
          <Select {...register("accommodation_category_id")}>
            <option value="">Select a category</option>
            {(categories.data ?? []).map((row) => (
              <option key={row.id} value={row.id}>
                {row.code} - {row.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Unit (optional)" error={errors.accommodation_unit_id?.message}>
          <Select {...register("accommodation_unit_id")}>
            <option value="">No unit assigned</option>
            {(units.data ?? [])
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
        <Field label="Status" error={errors.status_code?.message}>
          <Select {...register("status_code")}>
            <option value="tentative">tentative</option>
            <option value="confirmed">confirmed</option>
          </Select>
        </Field>
        <Field label="Check-in" error={errors.check_in_date?.message}>
          <Input type="date" {...register("check_in_date")} />
        </Field>
        <Field label="Check-out" error={errors.check_out_date?.message}>
          <Input type="date" {...register("check_out_date")} />
        </Field>
        <Field label="Base amount" error={errors.base_amount?.message}>
          <Input inputMode="decimal" {...register("base_amount")} />
        </Field>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="secondary" onClick={() => quote.mutate()} disabled={quote.isPending}>
            {quote.isPending ? "Quoting..." : "Get quote"}
          </Button>
          {quote.data && (
            <span className="text-sm text-gray-600">
              {quote.data.nights} nights × {quote.data.nightly_amount} = {quote.data.total}
            </span>
          )}
          {quote.error && <span className="text-sm text-red-700">{quote.error.message}</span>}
        </div>
        <div className="sticky bottom-0 z-10 -mx-1 flex bg-surface/95 py-2 backdrop-blur sm:static sm:bg-transparent sm:backdrop-blur-none">
          <Button type="submit" disabled={create.isPending || !isValid} className="w-40">
            {create.isPending ? "Creating..." : "Create"}
          </Button>
        </div>
        {create.error && <p className="text-sm text-red-700">{create.error.message}</p>}
      </form>
    </section>
  );
}
