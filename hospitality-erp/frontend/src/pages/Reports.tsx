import { useQuery } from "@tanstack/react-query";
import { Banknote, BedDouble, Boxes, RefreshCw } from "lucide-react";
import { useState, type ReactNode } from "react";
import { getOccupancyReport, getRevenueReport, getStockReport, requestIdOf } from "../api";
import { Button } from "../components/ui/button";
import { DataTable } from "../components/ui/data-table";
import { DateRangeField } from "../components/ui/date-range-field";
import { StatCard } from "../components/ui/stat-card";
import { PageHeader, Section } from "../components/layout/page";
import { ErrorState } from "../components/feedback/error-state";
import { formatDate, formatMoney } from "../lib/format";
import { addDaysIso, todayIso } from "../lib/dates";
import { t } from "../i18n/messages";

interface Props {
  token: string;
}

const today = todayIso();
const monthAgo = addDaysIso(-30);

function namedWithCode(name?: string, code?: string, fallback = ""): string {
  const cleanName = name?.trim();
  const cleanCode = code?.trim();
  if (cleanName && cleanCode && cleanName !== cleanCode) return `${cleanName} (${cleanCode})`;
  return cleanName || cleanCode || fallback;
}

function humanizeLineType(value: string): string {
  return value.replaceAll("_", " ").replace(/^\w/, (char) => char.toUpperCase());
}

export function Reports({ token }: Props) {
  const [range, setRange] = useState({ start: monthAgo, end: today });
  const [applied, setApplied] = useState(range);

  const occupancy = useQuery({
    queryKey: ["report", "occupancy", applied],
    queryFn: () => getOccupancyReport(token, applied.start, applied.end),
    refetchInterval: 60_000,
  });
  const revenue = useQuery({
    queryKey: ["report", "revenue", applied],
    queryFn: () => getRevenueReport(token, applied.start, applied.end),
    refetchInterval: 60_000,
  });
  const stock = useQuery({
    queryKey: ["report", "stock"],
    queryFn: () => getStockReport(token),
    refetchInterval: 60_000,
  });

  const roomsOccupied = (occupancy.data ?? []).reduce((sum, row) => sum + Number(row.rooms_occupied), 0);
  const revenueTotal = (revenue.data ?? []).reduce((sum, row) => sum + Number(row.amount), 0);
  const stockValue = (stock.data ?? []).reduce((sum, row) => sum + Number(row.value_amount), 0);

  const occupancyTrend = (() => {
    const byDate = new Map<string, number>();
    for (const row of occupancy.data ?? []) {
      byDate.set(row.stay_date, (byDate.get(row.stay_date) ?? 0) + Number(row.rooms_occupied));
    }
    return [...byDate.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([, value]) => value);
  })();
  const revenueTrend = (() => {
    const byDate = new Map<string, number>();
    for (const row of revenue.data ?? []) {
      byDate.set(row.business_date, (byDate.get(row.business_date) ?? 0) + Number(row.amount));
    }
    return [...byDate.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([, value]) => value);
  })();
  const stockTrend = (stock.data ?? []).slice(0, 12).map((row) => Number(row.value_amount));

  const loadingValue = (loading: boolean, value: ReactNode) =>
    loading ? <span className="inline-block h-8 w-20 animate-pulse rounded bg-line/70 align-middle" /> : value;

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("reports.title")}
        subtitle={t("reports.subtitle")}
        actions={
          <Button
            variant="secondary"
            onClick={() => { void occupancy.refetch(); void revenue.refetch(); void stock.refetch(); }}
            disabled={occupancy.isFetching || revenue.isFetching || stock.isFetching}
          >
            <RefreshCw size={16} aria-hidden="true" />
            {t("common.refresh")}
          </Button>
        }
      />

      {!occupancy.isLoading && !revenue.isLoading && !stock.isLoading && !occupancy.error && !revenue.error && !stock.error && (occupancy.data ?? []).length === 0 && (revenue.data ?? []).length === 0 && (stock.data ?? []).length === 0 && (
        <div className="rounded-card border border-line bg-canvas/40 px-4 py-3 text-sm text-muted">
          No report data yet. Once properties, rooms, and transactions are set up, reports will appear here. <a href="#properties" className="font-medium text-brand-strong underline">Open Properties setup</a>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-medium uppercase tracking-wide text-muted">Quick range:</span>
        {[
          { label: "Today", start: today, end: today },
          { label: "7 days", start: addDaysIso(-7), end: today },
          { label: "30 days", start: addDaysIso(-30), end: today },
        ].map((preset) => (
          <Button key={preset.label} variant="secondary" onClick={() => { const next = { start: preset.start, end: preset.end }; setRange(next); setApplied(next); }}>
            {preset.label}
          </Button>
        ))}
      </div>
      <DateRangeField
        value={range}
        onChange={setRange}
        pending={occupancy.isFetching || revenue.isFetching || stock.isFetching}
        onSubmit={(next) => {
          setRange(next);
          setApplied(next);
        }}
      />

      <div className="grid gap-3 sm:grid-cols-3">
        <StatCard
          label={t("reports.roomsOccupied")}
          value={loadingValue(occupancy.isLoading, roomsOccupied)}
          hint={t("reports.hintPeriod")}
          icon={BedDouble}
          trend={occupancyTrend.length > 1 ? occupancyTrend : undefined}
        />
        <StatCard
          label={t("reports.revenue")}
          value={loadingValue(revenue.isLoading, formatMoney(revenueTotal))}
          hint={t("reports.hintRevenue")}
          icon={Banknote}
          tone="accent"
          trend={revenueTrend.length > 1 ? revenueTrend : undefined}
        />
        <StatCard
          label={t("reports.stock")}
          value={loadingValue(stock.isLoading, formatMoney(stockValue))}
          hint={t("reports.hintStock")}
          icon={Boxes}
          trend={stockTrend.length > 1 ? stockTrend : undefined}
        />
      </div>

      <Section title={t("reports.occupancy")}>
        {occupancy.error ? (
          <ErrorState
            message={occupancy.error.message}
            onRetry={() => void occupancy.refetch()}
            requestId={requestIdOf(occupancy.error)}
          />
        ) : (
          <DataTable
            storageKey="reports-occupancy"
            columns={[
              {
                key: "property_name",
                header: t("reports.property"),
                render: (row) => (
                  <span>{namedWithCode(row.property_name, row.property_code, t("reports.unknownProperty"))}</span>
                ),
              },
              {
                key: "stay_date",
                header: t("reports.date"),
                sortable: true,
                render: (row) => <span className="whitespace-nowrap">{formatDate(row.stay_date)}</span>,
              },
              { key: "rooms_occupied", header: t("reports.roomsOccupied"), sortable: true },
            ]}
            caption={t("reports.occupancyCaption")}
            rows={occupancy.data ?? []}
            rowKey={(row) => `${row.property_id}-${row.stay_date}`}
            loading={occupancy.isLoading}
            searchable
            emptyTitle={t("reports.emptyOccupancy")}
            emptyDescription={t("reports.emptyOccupancyDesc")}
          />
        )}
      </Section>

      <Section title={t("reports.revenue")}>
        {revenue.error ? (
          <ErrorState
            message={revenue.error.message}
            onRetry={() => void revenue.refetch()}
            requestId={requestIdOf(revenue.error)}
          />
        ) : (
          <DataTable
            storageKey="reports-revenue"
            columns={[
              {
                key: "property_name",
                header: t("reports.property"),
                render: (row) => (
                  <span>{namedWithCode(row.property_name, row.property_code, t("reports.unknownProperty"))}</span>
                ),
              },
              {
                key: "business_date",
                header: t("reports.date"),
                sortable: true,
                render: (row) => <span className="whitespace-nowrap">{formatDate(row.business_date)}</span>,
              },
              {
                key: "line_type",
                header: t("reports.lineType"),
                sortable: true,
                render: (row) => humanizeLineType(row.line_type),
              },
              {
                key: "amount",
                header: t("reports.amount"),
                sortable: true,
                render: (row) => <span className="tabular-nums">{formatMoney(row.amount)}</span>,
              },
            ]}
            caption={t("reports.revenueCaption")}
            rows={revenue.data ?? []}
            rowKey={(row) => `${row.property_id}-${row.business_date}-${row.line_type}`}
            loading={revenue.isLoading}
            searchable
            emptyTitle={t("reports.emptyRevenue")}
            emptyDescription={t("reports.emptyRevenueDesc")}
          />
        )}
      </Section>

      <Section title={t("reports.stock")}>
        {stock.error ? (
          <ErrorState
            message={stock.error.message}
            onRetry={() => void stock.refetch()}
            requestId={requestIdOf(stock.error)}
          />
        ) : (
          <DataTable
            storageKey="reports-stock"
            columns={[
              {
                key: "item_name",
                header: t("reports.item"),
                render: (row) => <span>{namedWithCode(row.item_name, row.item_code, t("reports.unknownItem"))}</span>,
              },
              {
                key: "warehouse_name",
                header: t("reports.warehouse"),
                render: (row) => (
                  <span>{namedWithCode(row.warehouse_name, row.warehouse_code, t("reports.unknownWarehouse"))}</span>
                ),
              },
              {
                key: "quantity",
                header: t("reports.quantity"),
                sortable: true,
                render: (row) => {
                  const value = Number(row.quantity);
                  return (
                    <span className="tabular-nums">
                      {row.quantity.trim() && !Number.isNaN(value) ? value.toLocaleString() : row.quantity || "—"}
                    </span>
                  );
                },
              },
              {
                key: "value_amount",
                header: t("reports.value"),
                sortable: true,
                render: (row) => <span className="tabular-nums">{formatMoney(row.value_amount)}</span>,
              },
            ]}
            caption={t("reports.stockCaption")}
            rows={stock.data ?? []}
            rowKey={(row) => `${row.item_id}-${row.warehouse_id}`}
            loading={stock.isLoading}
            searchable
            emptyTitle={t("reports.emptyStock")}
            emptyDescription={t("reports.emptyStockDesc")}
          />
        )}
      </Section>
    </div>
  );
}
