import { useEffect, useState } from "react";
import { createReservation, listReservations, type Reservation } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";

interface Props {
  token: string;
}

const emptyForm = {
  property_id: "",
  guest_profile_id: "",
  accommodation_category_id: "",
  accommodation_unit_id: "",
  status_code: "tentative",
  check_in_date: "",
  check_out_date: "",
  base_amount: "0",
};

export function Reservations({ token }: Props) {
  const [rows, setRows] = useState<Reservation[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      setRows(await listReservations(token));
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reservations");
    }
  }

  useEffect(() => {
    void refresh();
  }, [token]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    try {
      await createReservation(token, {
        ...form,
        accommodation_unit_id: form.accommodation_unit_id || undefined,
      });
      setForm(emptyForm);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create reservation");
    }
  }

  function textField(name: keyof typeof emptyForm, label: string, type = "text") {
    return (
      <label className="grid gap-1 text-sm font-medium">
        {label}
        <Input
          type={type}
          value={form[name]}
          onChange={(e) => setForm({ ...form, [name]: e.target.value })}
          required={name !== "accommodation_unit_id"}
        />
      </label>
    );
  }

  return (
    <section>
      <h2 className="mb-2 text-lg font-semibold">Reservations</h2>
      {error && <p className="text-sm text-red-700">{error}</p>}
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
            {rows.map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3 font-mono">{row.code}</td>
                <td className="py-2 pr-3">{row.status_code}</td>
                <td className="py-2 pr-3">{row.check_in_date}</td>
                <td className="py-2 pr-3">{row.check_out_date}</td>
                <td className="py-2">{row.total_amount}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3 className="mb-2 text-base font-semibold">New reservation</h3>
      <form onSubmit={submit} className="grid max-w-xl gap-3">
        {textField("property_id", "Property ID")}
        {textField("guest_profile_id", "Guest profile ID")}
        {textField("accommodation_category_id", "Category ID")}
        {textField("accommodation_unit_id", "Unit ID (optional)")}
        <label className="grid gap-1 text-sm font-medium">
          Status
          <select
            className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm"
            value={form.status_code}
            onChange={(e) => setForm({ ...form, status_code: e.target.value })}
          >
            <option value="tentative">tentative</option>
            <option value="confirmed">confirmed</option>
          </select>
        </label>
        {textField("check_in_date", "Check-in", "date")}
        {textField("check_out_date", "Check-out", "date")}
        {textField("base_amount", "Base amount")}
        <Button type="submit" className="w-40">
          Create
        </Button>
      </form>
    </section>
  );
}
