import { useEffect, useState } from "react";
import { createReservation, listReservations, type Reservation } from "../api";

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

  function field(name: keyof typeof emptyForm, label: string, type = "text") {
    return (
      <label>
        {label}
        <input
          type={type}
          value={form[name]}
          onChange={(e) => setForm({ ...form, [name]: e.target.value })}
          required={!["accommodation_unit_id"].includes(name)}
        />
      </label>
    );
  }

  return (
    <section>
      <h2>Reservations</h2>
      {error && <p className="error">{error}</p>}
      <table>
        <thead>
          <tr>
            <th>Code</th>
            <th>Status</th>
            <th>Check-in</th>
            <th>Check-out</th>
            <th>Total</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td>{row.code}</td>
              <td>{row.status_code}</td>
              <td>{row.check_in_date}</td>
              <td>{row.check_out_date}</td>
              <td>{row.total_amount}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>New reservation</h3>
      <form onSubmit={submit}>
        {field("property_id", "Property ID")}
        {field("guest_profile_id", "Guest profile ID")}
        {field("accommodation_category_id", "Category ID")}
        {field("accommodation_unit_id", "Unit ID (optional)")}
        <label>
          Status
          <select value={form.status_code} onChange={(e) => setForm({ ...form, status_code: e.target.value })}>
            <option value="tentative">tentative</option>
            <option value="confirmed">confirmed</option>
          </select>
        </label>
        {field("check_in_date", "Check-in", "date")}
        {field("check_out_date", "Check-out", "date")}
        {field("base_amount", "Base amount")}
        <button type="submit">Create</button>
      </form>
    </section>
  );
}
