import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { getOccupancyReport, getRevenueReport, getStockReport } from "../api";
import { Button } from "../components/ui/button";
import { dateRangePreset, type DateRangePreset } from "../lib/dates";
import { Input } from "../components/ui/input";

interface Props {
  token: string;
}

const today = new Date().toISOString().slice(0, 10);
const monthAgo = new Date(Date.now() - 30 * 24 * 3600 * 1000).toISOString().slice(0, 10);

export function Reports({ token }: Props) {
  const [range, setRange] = useState({ start: monthAgo, end: today });
  const [applied, setApplied] = useState(range);

  const occupancy = useQuery({
    queryKey: ["report", "occupancy", applied],
    queryFn: () => getOccupancyReport(token, applied.start, applied.end),
  });
  const revenue = useQuery({
    queryKey: ["report", "revenue", applied],
    queryFn: () => getRevenueReport(token, applied.start, applied.end),
  });
  const stock = useQuery({
    queryKey: ["report", "stock"],
    queryFn: () => getStockReport(token),
  });

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Reports</h2>
      <div className="flex flex-wrap gap-2">
        {(["today", "7d", "30d", "month"] as DateRangePreset[]).map((preset) => (
          <Button
            key={preset}
            variant="secondary"
            onClick={() => {
              const range = dateRangePreset(preset);
              setRange(range);
              setApplied(range);
            }}
          >
            {preset === "today"
              ? "Today"
              : preset === "7d"
                ? "Last 7 days"
                : preset === "30d"
                  ? "Last 30 days"
                  : "This month"}
          </Button>
        ))}
      </div>
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          setApplied(range);
        }}
      >
        <label className="grid gap-1 text-sm font-medium">
          Start
          <Input type="date" value={range.start} onChange={(e) => setRange({ ...range, start: e.target.value })} />
        </label>
        <label className="grid gap-1 text-sm font-medium">
          End
          <Input type="date" value={range.end} onChange={(e) => setRange({ ...range, end: e.target.value })} />
        </label>
        <Button type="submit">Apply</Button>
      </form>

      <div>
        <h3 className="mb-1 text-base font-semibold">Occupancy</h3>
        {occupancy.error && <p className="text-sm text-red-700">{occupancy.error.message}</p>}
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Property</th>
              <th className="py-2 pr-3">Date</th>
              <th className="py-2">Rooms occupied</th>
            </tr>
          </thead>
          <tbody>
            {(occupancy.data ?? []).map((row) => (
              <tr key={`${row.property_id}-${row.stay_date}`} className="border-b border-gray-100">
                <td className="py-1 pr-3 font-mono text-xs">{row.property_id}</td>
                <td className="py-1 pr-3">{row.stay_date}</td>
                <td className="py-1">{row.rooms_occupied}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div>
        <h3 className="mb-1 text-base font-semibold">Revenue</h3>
        {revenue.error && <p className="text-sm text-red-700">{revenue.error.message}</p>}
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Date</th>
              <th className="py-2 pr-3">Line type</th>
              <th className="py-2">Amount</th>
            </tr>
          </thead>
          <tbody>
            {(revenue.data ?? []).map((row) => (
              <tr key={`${row.business_date}-${row.line_type}`} className="border-b border-gray-100">
                <td className="py-1 pr-3">{row.business_date}</td>
                <td className="py-1 pr-3">{row.line_type}</td>
                <td className="py-1">{row.amount}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div>
        <h3 className="mb-1 text-base font-semibold">Stock value</h3>
        {stock.error && <p className="text-sm text-red-700">{stock.error.message}</p>}
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Item</th>
              <th className="py-2 pr-3">Warehouse</th>
              <th className="py-2 pr-3">Quantity</th>
              <th className="py-2">Value</th>
            </tr>
          </thead>
          <tbody>
            {(stock.data ?? []).map((row) => (
              <tr key={`${row.item_id}-${row.warehouse_id}`} className="border-b border-gray-100">
                <td className="py-1 pr-3 font-mono text-xs">{row.item_id}</td>
                <td className="py-1 pr-3 font-mono text-xs">{row.warehouse_id}</td>
                <td className="py-1 pr-3">{row.quantity}</td>
                <td className="py-1">{row.value_amount}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
