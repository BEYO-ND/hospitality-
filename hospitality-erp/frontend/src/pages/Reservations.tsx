import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { createReservation, listAccommodationCategories, listAccommodationUnits, listGuestProfiles, listProperties, listReservations, quoteRate } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { TableSkeleton } from "../components/ui/skeleton";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { toast } from "../components/ui/toast";
import { formatMoney } from "../lib/format";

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

export function Reservations({ token, defaultPropertyId }: Props) {
  const queryClient = useQueryClient();
  const reservations = useQuery({ queryKey: ["reservations"], queryFn: () => listReservations(token) });
  const guests = useQuery({ queryKey: ["guest-profiles"], queryFn: () => listGuestProfiles(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const categories = useQuery({ queryKey: ["accommodation-categories"], queryFn: () => listAccommodationCategories(token) });
  const units = useQuery({ queryKey: ["accommodation-units"], queryFn: () => listAccommodationUnits(token) });
  const {
    register,
    handleSubmit,
    reset,
    setValue,
    watch,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { ...defaults, property_id: defaultPropertyId ?? "" },
  });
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
      createReservation(token, { ...values, accommodation_unit_id: values.accommodation_unit_id || undefined }),
    onSuccess: () => {
      reset({ ...defaults, property_id: defaultPropertyId ?? "" });
      toast("Reservation created", "success");
      void queryClient.invalidateQueries({ queryKey: ["reservations"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  return (
    <section>
      <h2 className="mb-2 text-lg font-semibold">Reservations</h2>
      {reservations.isLoading ? (
        <TableSkeleton rows={4} columns={5} />
      ) : reservations.error ? (
        <ErrorState message={reservations.error.message} onRetry={() => void reservations.refetch()} />
      ) : (reservations.data ?? []).length === 0 ? (
        <EmptyState title="No reservations yet" description="Create the first reservation with the form below." />
      ) : (
      <div className="overflow-x-auto">
        <table className="mb-6 w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Code</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2 pr-3">Check-in</th>
              <th className="py-2 pr-3">Check-out</th>
              <th className="py-2">Total</th>
            </tr>
          </thead>
          <tbody>
            {(reservations.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3 font-mono">{row.code}</td>
                <td className="py-2 pr-3"><StatusBadge status={row.status_code} /></td>
                <td className="py-2 pr-3">{row.check_in_date}</td>
                <td className="py-2 pr-3">{row.check_out_date}</td>
                <td className="py-2">{formatMoney(row.total_amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      )}
      <h3 className="mb-2 text-base font-semibold">New reservation</h3>
      <form onSubmit={handleSubmit((values) => create.mutate(values))} className="grid max-w-xl gap-3">
        <Field label="Property" error={errors.property_id?.message}>
          <Select {...register("property_id")}>
            <option value="">Select a property</option>
            {(properties.data ?? []).map((row) => (
              <option key={row.id} value={row.id}>
                {row.code} - {row.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Guest profile" error={errors.guest_profile_id?.message}>
          <Select {...register("guest_profile_id")}>
            <option value="">Select a guest</option>
            {(guests.data ?? []).map((row) => (
              <option key={row.id} value={row.id}>
                {row.name}
              </option>
            ))}
          </Select>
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
              .filter((row) => !watch("accommodation_category_id") || row.accommodation_category_id === watch("accommodation_category_id"))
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
          <Input {...register("base_amount")} />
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
        <Button type="submit" disabled={create.isPending} className="w-40">
          {create.isPending ? "Creating..." : "Create"}
        </Button>
        {create.error && <p className="text-sm text-red-700">{create.error.message}</p>}
      </form>
    </section>
  );
}

function Field({ label, error, children }: { label: string; error?: string; children: React.ReactNode }) {
  return (
    <label className="grid gap-1 text-sm font-medium">
      {label}
      {children}
      {error && <span className="text-xs font-normal text-red-700">{error}</span>}
    </label>
  );
}
