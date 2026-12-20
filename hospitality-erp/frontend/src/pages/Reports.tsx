import { useQuery } from "@tanstack/react-query";
import { Banknote, BedDouble, Boxes } from "lucide-react";
import { useState } from "react";
import { getOccupancyReport, getRevenueReport, getStockReport } from "../api";
import { Button } from "../components/ui/button";
import { DataTable } from "../components/ui/data-table";
import { StatCard } from "../components/ui/stat-card";
import { dateRangePreset, type DateRangePreset } from "../lib/dates";
import { Input } from "../components/ui/input";
import { PageHeader, Section } from "../components/layout/page";
import { ErrorState } from "../components/feedback/error-state";
import { formatMoney } from "../lib/format";

interface Props {
  token: string;
}

const today = new Date().toISOString().slice(0, 10);
const monthAgo = new Date(Date.now() - 30 * 24 * 3600 * 1000).toISOString().slice(0, 10);

const PRESET_LABELS: Record<DateRangePreset, string> = {
  today: "Today",
  "7d": "Last 7 days",
  "30d": "Last 30 days",
  month: "This month",
};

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

  const roomsOccupied = (occupancy.data ?? []).reduce((sum, row) => sum + Number(row.rooms_occupied), 0);
  const revenueTotal = (revenue.data ?? []).reduce((sum, row) => sum + Number(row.amount), 0);
  const stockValue = (stock.data ?? []).reduce((sum, row) => sum + Number(row.value_amount), 0);

  return (
    <div className="grid gap-6">
      <PageHeader
        title="Reports"
        subtitle="Occupancy, revenue and stock value for the selected period."
        actions={
          <div className="flex flex-wrap gap-2">
            {(["today", "7d", "30d", "month"] as DateRangePreset[]).map((preset) => (
              <Button
                key={preset}
                variant="secondary"
                onClick={() => {
                  const next = dateRangePreset(preset);
                  setRange(next);
                  setApplied(next);
                }}
              >
                {PRESET_LABELS[preset]}
              </Button>
            ))}
          </div>
        }
      />

      <form
        className="flex flex-wrap items-end gap-3 rounded-card border border-line bg-surface p-4 shadow-card"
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

      <div className="grid gap-3 sm:grid-cols-3">
        <StatCard label="Rooms occupied" value={roomsOccupied} hint="For the selected period" icon={BedDouble} />
        <StatCard
          label="Revenue"
          value={formatMoney(revenueTotal)}
          hint="All revenue lines"
          icon={Banknote}
          tone="accent"
        />
        <StatCard label="Stock value" value={formatMoney(stockValue)} hint="On hand, all warehouses" icon={Boxes} />
      </div>

      <Section title="Occupancy">
        {occupancy.error ? (
          <ErrorState message={occupancy.error.message} onRetry={() => void occupancy.refetch()} />
        ) : (
          <DataTable
            columns={[
              { key: "property_id", header: "Property", render: (row) => <span className="font-mono text-xs">{row.property_id}</span> },
              { key: "stay_date", header: "Date", sortable: true },
              { key: "rooms_occupied", header: "Rooms occupied", sortable: true },
            ]}
            rows={occupancy.data ?? []}
            rowKey={(row) => `${row.property_id}-${row.stay_date}`}
            loading={occupancy.isLoading}
            searchable
            emptyTitle="No occupancy data"
            emptyDescription="There are no room nights recorded for this period."
          />
        )}
      </Section>

      <Section title="Revenue">
        {revenue.error ? (
          <ErrorState message={revenue.error.message} onRetry={() => void revenue.refetch()} />
        ) : (
          <DataTable
            columns={[
              { key: "business_date", header: "Date", sortable: true },
              { key: "line_type", header: "Line type", sortable: true },
              { key: "amount", header: "Amount", sortable: true },
            ]}
            rows={revenue.data ?? []}
            rowKey={(row) => `${row.business_date}-${row.line_type}`}
            loading={revenue.isLoading}
            searchable
            emptyTitle="No revenue yet"
            emptyDescription="No revenue lines were posted in this period."
          />
        )}
      </Section>

      <Section title="Stock value">
        {stock.error ? (
          <ErrorState message={stock.error.message} onRetry={() => void stock.refetch()} />
        ) : (
          <DataTable
            columns={[
              { key: "item_id", header: "Item", render: (row) => <span className="font-mono text-xs">{row.item_id}</span> },
              { key: "warehouse_id", header: "Warehouse", render: (row) => <span className="font-mono text-xs">{row.warehouse_id}</span> },
              { key: "quantity", header: "Quantity", sortable: true },
              { key: "value_amount", header: "Value", sortable: true },
            ]}
            rows={stock.data ?? []}
            rowKey={(row) => `${row.item_id}-${row.warehouse_id}`}
            loading={stock.isLoading}
            searchable
            emptyTitle="No stock on hand"
            emptyDescription="No stock balances have been posted yet."
          />
        )}
      </Section>
    </div>
  );
}
