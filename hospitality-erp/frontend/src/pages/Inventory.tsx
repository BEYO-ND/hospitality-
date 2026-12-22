import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { listStockBalances, listStockMovements, postStockMovement } from "../api";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { DataTable } from "../components/ui/data-table";
import { ErrorState } from "../components/feedback/error-state";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney } from "../lib/format";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";
import { toast } from "../components/ui/toast";

type MovementRow = Awaited<ReturnType<typeof listStockMovements>>[number];

interface Props {
  token: string;
}

const emptyMovement = {
  property_id: "",
  item_id: "",
  warehouse_id: "",
  uom_id: "",
  movement_type: "receipt",
  quantity: "1",
  unit_cost: "0",
};

export function Inventory({ token }: Props) {
  const queryClient = useQueryClient();
  const [movement, setMovement] = useState(emptyMovement);

  const balances = useQuery({ queryKey: ["stock-balances"], queryFn: () => listStockBalances(token) });
  const movements = useQuery({ queryKey: ["stock-movements"], queryFn: () => listStockMovements(token) });
  const post = useMutation({
    mutationFn: () =>
      postStockMovement(token, {
        ...movement,
        unit_cost: movement.movement_type === "receipt" ? movement.unit_cost : undefined,
        source_module: "ui",
        idempotency_key: `ui-${Date.now()}`,
      }),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["stock-movements"] });
      const previous = queryClient.getQueryData<MovementRow[]>(["stock-movements"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<MovementRow[]>(["stock-movements"], (rows = []) => [
        {
          id: tempId,
          movement_type: movement.movement_type,
          quantity: movement.quantity,
          unit_cost: movement.unit_cost,
        } as MovementRow,
        ...rows,
      ]);
      return { previous };
    },
    onError: (_error: Error, _variables: void, context: { previous?: MovementRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["stock-movements"], context.previous);
      }
      toast(_error.message, "error");
    },
    onSuccess: () => {
      setMovement(emptyMovement);
      toast(t("inventory.posted"), "success");
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["stock-balances"] });
      void queryClient.invalidateQueries({ queryKey: ["stock-movements"] });
    },
  });

  return (
    <div className="grid gap-6">
      <PageHeader title={t("inventory.title")} subtitle={t("inventory.subtitle")} />

      <Section title={t("inventory.balances")}>
        {balances.error ? (
          <ErrorState message={balances.error.message} onRetry={() => void balances.refetch()} />
        ) : (
          <DataTable
            storageKey="inventory-balances"
            caption={t("inventory.balancesCaption")}
            columns={[
              {
                key: "item_id",
                header: t("inventory.item"),
                render: (row) => <span className="font-mono text-xs">{row.item_id}</span>,
              },
              {
                key: "warehouse_id",
                header: t("inventory.warehouse"),
                render: (row) => <span className="font-mono text-xs">{row.warehouse_id}</span>,
              },
              { key: "quantity", header: t("inventory.quantity"), sortable: true },
              { key: "average_cost", header: t("inventory.averageCost"), sortable: true },
            ]}
            rows={balances.data ?? []}
            rowKey={(row) => `${row.item_id}-${row.warehouse_id}`}
            loading={balances.isLoading}
            searchable
            emptyTitle={t("inventory.emptyBalances")}
            emptyDescription={t("inventory.emptyBalancesDesc")}
          />
        )}
      </Section>

      <Section title={t("inventory.movements")}>
        {movements.error ? (
          <ErrorState message={movements.error.message} onRetry={() => void movements.refetch()} />
        ) : (
          <DataTable
            storageKey="inventory-movements"
            caption={t("inventory.movementsCaption")}
            columns={[
              { key: "movement_type", header: t("inventory.type"), sortable: true },
              { key: "quantity", header: "Quantity", sortable: true },
              {
                key: "unit_cost",
                header: t("inventory.unitCost"),
                sortable: true,
                render: (row) => formatMoney(row.unit_cost),
              },
            ]}
            rows={movements.data ?? []}
            rowKey={(row) => row.id}
            loading={movements.isLoading}
            searchable
            emptyTitle={t("inventory.emptyMovements")}
            emptyDescription={t("inventory.emptyMovementsDesc")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("post-movement")}>
                {t("inventory.post")}
              </Button>
            }
          />
        )}
      </Section>

      <Section title={t("inventory.postMovement")}>
        <div id="post-movement" className="grid max-w-xl gap-3">
          <label className="grid gap-1 text-sm font-medium">
            {t("inventory.type")}
            <select
              className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
              value={movement.movement_type}
              onChange={(e) => setMovement({ ...movement, movement_type: e.target.value })}
            >
              <option value="receipt">receipt</option>
              <option value="issue">issue</option>
              <option value="consumption">consumption</option>
              <option value="adjustment">adjustment</option>
            </select>
          </label>
          <Input
            placeholder={t("common.propertyId")}
            value={movement.property_id}
            onChange={(e) => setMovement({ ...movement, property_id: e.target.value })}
          />
          <Input
            placeholder={t("inventory.itemId")}
            value={movement.item_id}
            onChange={(e) => setMovement({ ...movement, item_id: e.target.value })}
          />
          <Input
            placeholder={t("inventory.warehouseId")}
            value={movement.warehouse_id}
            onChange={(e) => setMovement({ ...movement, warehouse_id: e.target.value })}
          />
          <Input
            placeholder={t("inventory.uomId")}
            value={movement.uom_id}
            onChange={(e) => setMovement({ ...movement, uom_id: e.target.value })}
          />
          <Input
            placeholder={t("common.quantity")}
            value={movement.quantity}
            onChange={(e) => setMovement({ ...movement, quantity: e.target.value })}
          />
          {movement.movement_type === "receipt" && (
            <Input
              placeholder={t("common.unitCost")}
              value={movement.unit_cost}
              onChange={(e) => setMovement({ ...movement, unit_cost: e.target.value })}
            />
          )}
          <Button className="w-40" disabled={post.isPending} onClick={() => post.mutate()}>
            {post.isPending ? t("inventory.posting") : t("inventory.post")}
          </Button>
          {post.error && <InlineError error={post.error} />}
        </div>
      </Section>
    </div>
  );
}
