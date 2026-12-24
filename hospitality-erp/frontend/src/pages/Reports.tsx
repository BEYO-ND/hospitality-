import { useQuery } from "@tanstack/react-query";
import { Banknote, BedDouble, Boxes } from "lucide-react";
import { useState } from "react";
import { getOccupancyReport, getRevenueReport, getStockReport, requestIdOf } from "../api";
import { DataTable } from "../components/ui/data-table";
import { DateRangeField } from "../components/ui/date-range-field";
import { StatCard } from "../components/ui/stat-card";
import { PageHeader, Section } from "../components/layout/page";
import { ErrorState } from "../components/feedback/error-state";
import { formatMoney } from "../lib/format";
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
      <PageHeader title={t("reports.title")} subtitle={t("reports.subtitle")} />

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
          value={roomsOccupied}
          hint={t("reports.hintPeriod")}
          icon={BedDouble}
        />
        <StatCard
          label={t("reports.revenue")}
          value={formatMoney(revenueTotal)}
          hint={t("reports.hintRevenue")}
          icon={Banknote}
          tone="accent"
        />
        <StatCard
          label={t("reports.stock")}
          value={formatMoney(stockValue)}
          hint={t("reports.hintStock")}
          icon={Boxes}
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
              { key: "stay_date", header: t("reports.date"), sortable: true },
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
              { key: "business_date", header: t("reports.date"), sortable: true },
              {
                key: "line_type",
                header: t("reports.lineType"),
                sortable: true,
                render: (row) => humanizeLineType(row.line_type),
              },
              { key: "amount", header: t("reports.amount"), sortable: true },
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
              { key: "quantity", header: t("reports.quantity"), sortable: true },
              { key: "value_amount", header: t("reports.value"), sortable: true },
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
