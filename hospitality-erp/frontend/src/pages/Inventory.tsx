import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import {
  createInventoryItem,
  listInventoryCategories,
  listInventoryItems,
  listProperties,
  listStockBalances,
  listStockMovements,
  listUoms,
  listWarehouses,
  postStockMovement,
} from "../api";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { EntitySelect } from "../components/ui/entity-select";
import { Checkbox } from "../components/ui/checkbox";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { DataTable } from "../components/ui/data-table";
import { ErrorState } from "../components/feedback/error-state";
import { PageHeader, Section } from "../components/layout/page";
import { formatMoney, humanizeCode } from "../lib/format";
import { t } from "../i18n/messages";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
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
  const [item, setItem] = useState({
    code: "",
    name: "",
    category_id: "",
    base_uom_id: "",
    property_id: "",
    is_batch_tracked: false,
    is_expiry_tracked: false,
  });

  const balances = useQuery({ queryKey: ["stock-balances"], queryFn: () => listStockBalances(token) });
  const movements = useQuery({ queryKey: ["stock-movements"], queryFn: () => listStockMovements(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const items = useQuery({ queryKey: ["inventory-items"], queryFn: () => listInventoryItems(token) });
  const warehouses = useQuery({ queryKey: ["warehouses"], queryFn: () => listWarehouses(token) });
  const uoms = useQuery({ queryKey: ["uoms"], queryFn: () => listUoms(token) });
  const categories = useQuery({ queryKey: ["inventory-categories"], queryFn: () => listInventoryCategories(token) });

  const canPost =
    !!movement.property_id &&
    !!movement.item_id &&
    !!movement.warehouse_id &&
    !!movement.uom_id &&
    movement.quantity.trim() !== "" &&
    Number(movement.quantity) > 0;

  const canCreateItem =
    item.code.trim() !== "" && item.name.trim() !== "" && item.category_id !== "" && item.base_uom_id !== "";

  const lowStock = useMemo(
    () => (balances.data ?? []).filter((row) => Number(row.quantity) <= 0),
    [balances.data],
  );
  useUnsavedChanges(
    !!(
      movement.property_id !== emptyMovement.property_id ||
      movement.item_id !== emptyMovement.item_id ||
      movement.warehouse_id !== emptyMovement.warehouse_id ||
      movement.uom_id !== emptyMovement.uom_id ||
      movement.movement_type !== emptyMovement.movement_type ||
      movement.quantity !== emptyMovement.quantity ||
      movement.unit_cost !== emptyMovement.unit_cost ||
      item.code ||
      item.name ||
      item.category_id ||
      item.base_uom_id ||
      item.property_id ||
      item.is_batch_tracked ||
      item.is_expiry_tracked
    ),
  );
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

  const createItemMutation = useMutation({
    mutationFn: () =>
      createInventoryItem(token, {
        code: item.code.trim(),
        name: item.name.trim(),
        category_id: item.category_id,
        base_uom_id: item.base_uom_id,
        property_id: item.property_id || undefined,
        is_batch_tracked: item.is_batch_tracked,
        is_expiry_tracked: item.is_expiry_tracked,
      }),
    onSuccess: () => {
      setItem({ code: "", name: "", category_id: "", base_uom_id: "", property_id: "", is_batch_tracked: false, is_expiry_tracked: false });
      toast(t("inventory.itemCreated"), "success");
      void queryClient.invalidateQueries({ queryKey: ["inventory-items"] });
    },
  });

  const referenceErrors = [
    { query: properties, label: t("common.property") },
    { query: items, label: t("inventory.item") },
    { query: warehouses, label: t("inventory.warehouse") },
    { query: uoms, label: t("inventory.uom") },
    { query: categories, label: t("inventory.category") },
  ].filter((entry) => entry.query.error);

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("inventory.title")}
        subtitle={t("inventory.subtitle")}
        actions={<Button onClick={() => scrollToSection("post-movement")}>{t("inventory.post")}</Button>}
      />

      {referenceErrors.length > 0 && (
        <div className="grid gap-2">
          {referenceErrors.map(({ query, label }) => (
            <div key={label} className="grid gap-1">
              <span className="text-xs font-medium text-muted">{label}</span>
              <InlineError error={query.error} onRetry={() => void query.refetch()} />
            </div>
          ))}
        </div>
      )}

      {lowStock.length > 0 && (
        <div className="rounded-card border border-warning/30 bg-warning/5 p-3 text-sm">
          <p className="font-medium text-ink">{t("inventory.lowStockTitle", { count: lowStock.length })}</p>
          <p className="mt-1 text-muted">{t("inventory.lowStockDesc")}</p>
        </div>
      )}
      <Section title={t("inventory.balances")}>
        {balances.error ? (
          <ErrorState message={balances.error.message} onRetry={() => void balances.refetch()} />
        ) : (
          <DataTable
            storageKey="inventory-balances"
            caption={t("inventory.balancesCaption")}
            columns={[
              {
                key: "item_name",
                header: t("inventory.item"),
                sortable: true,
                render: (row) => (
                  <span>
                    {row.item_name || "—"}
                    {row.item_code && <span className="ml-1 text-xs text-muted">({row.item_code})</span>}
                  </span>
                ),
              },
              {
                key: "warehouse_name",
                header: t("inventory.warehouse"),
                sortable: true,
                render: (row) => <span>{row.warehouse_name || "—"}</span>,
              },
              { key: "quantity", header: t("inventory.quantity"), sortable: true },
              {
                key: "average_cost",
                header: t("inventory.averageCost"),
                sortable: true,
                render: (row) => formatMoney(row.average_cost),
              },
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
              {
                key: "movement_type",
                header: t("inventory.type"),
                sortable: true,
                render: (row) => humanizeCode(row.movement_type),
              },
              {
                key: "item_name",
                header: t("inventory.item"),
                sortable: true,
                render: (row) => <span>{row.item_name || "—"}</span>,
              },
              {
                key: "warehouse_name",
                header: t("inventory.warehouse"),
                render: (row) => <span>{row.warehouse_name || "—"}</span>,
              },
              { key: "quantity", header: t("inventory.quantity"), sortable: true },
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

      <Section title={t("inventory.newItem")}>
        <div id="new-item" className="grid max-w-xl gap-3">
          <Field label={t("common.code")}>
            <Input
              placeholder={t("common.code")}
              value={item.code}
              onChange={(event) => setItem({ ...item, code: event.target.value })}
            />
          </Field>
          <Field label={t("common.name")}>
            <Input
              placeholder={t("common.name")}
              value={item.name}
              onChange={(event) => setItem({ ...item, name: event.target.value })}
            />
          </Field>
          <EntitySelect
            label={t("inventory.category")}
            options={(categories.data ?? []).map((row) => ({ value: row.id, label: row.name, description: row.code }))}
            value={item.category_id}
            onChange={(category_id) => setItem({ ...item, category_id })}
            disabled={categories.isLoading || Boolean(categories.error)}
            emptyMessage="No inventory categories found."
          />
          <EntitySelect
            label={t("inventory.baseUom")}
            options={(uoms.data ?? []).map((row) => ({ value: row.id, label: row.name, description: row.code }))}
            value={item.base_uom_id}
            onChange={(base_uom_id) => setItem({ ...item, base_uom_id })}
            disabled={uoms.isLoading || Boolean(uoms.error)}
            emptyMessage="No units of measure found."
          />
          <EntitySelect
            label={t("common.property")}
            options={(properties.data ?? []).map((row) => ({ value: row.id, label: row.name, description: row.code }))}
            value={item.property_id}
            onChange={(property_id) => setItem({ ...item, property_id })}
            disabled={properties.isLoading || Boolean(properties.error)}
            emptyMessage="No properties found."
            emptyAction={!properties.error ? <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a> : undefined}
          />
          <label className="flex items-center gap-2 text-sm">
            <Checkbox checked={item.is_batch_tracked} onChange={(event) => setItem({ ...item, is_batch_tracked: event.target.checked })} />
            {t("inventory.isBatchTracked")}
          </label>
          <label className="flex items-center gap-2 text-sm">
            <Checkbox checked={item.is_expiry_tracked} onChange={(event) => setItem({ ...item, is_expiry_tracked: event.target.checked })} />
            {t("inventory.isExpiryTracked")}
          </label>
          <Button
            className="w-40"
            disabled={createItemMutation.isPending || !canCreateItem}
            onClick={() => createItemMutation.mutate()}
          >
            {createItemMutation.isPending ? t("inventory.creating") : t("inventory.createItem")}
          </Button>
          {createItemMutation.error && <InlineError error={createItemMutation.error} />}
        </div>
      </Section>

      <Section title={t("inventory.postMovement")}>
        <div id="post-movement" className="grid max-w-xl gap-3">
          <Field label={t("inventory.type")}>
            <Select
              value={movement.movement_type}
              onChange={(e) => setMovement({ ...movement, movement_type: e.target.value })}
            >
              {["receipt", "issue", "consumption", "adjustment"].map((type) => (
                <option key={type} value={type}>
                  {humanizeCode(type)}
                </option>
              ))}
            </Select>
          </Field>
          <EntitySelect
            label={t("common.property")}
            options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
            value={movement.property_id}
            onChange={(property_id) => setMovement({ ...movement, property_id, warehouse_id: "" })}
            disabled={properties.isLoading || Boolean(properties.error)}
            emptyMessage="No properties found."
            emptyAction={!properties.error ? <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a> : undefined}
          />
          <EntitySelect
            label={t("inventory.item")}
            options={(items.data ?? [])
              .filter((i) => i.status !== "inactive")
              .map((i) => ({ value: i.id, label: i.name, description: i.code }))}
            value={movement.item_id}
            onChange={(item_id) => {
              const item = (items.data ?? []).find((i) => i.id === item_id);
              setMovement({
                ...movement,
                item_id,
                uom_id: item?.base_uom_id ?? movement.uom_id,
                property_id: movement.property_id || item?.property_id || "",
              });
            }}
            disabled={items.isLoading || Boolean(items.error)}
            emptyMessage={items.error ? "Inventory items could not be loaded." : "No inventory items found. Create an item first."}
          />
          <EntitySelect
            label={t("inventory.warehouse")}
            options={(warehouses.data ?? []).map((w) => ({ value: w.id, label: w.name, description: w.code }))}
            value={movement.warehouse_id}
            onChange={(warehouse_id) => setMovement({ ...movement, warehouse_id })}
            disabled={warehouses.isLoading || Boolean(warehouses.error)}
            emptyMessage="No warehouses found."
          />
          <EntitySelect
            label={t("inventory.uom")}
            options={(uoms.data ?? []).map((u) => ({ value: u.id, label: u.name, description: u.code }))}
            value={movement.uom_id}
            onChange={(uom_id) => setMovement({ ...movement, uom_id })}
            disabled={uoms.isLoading || Boolean(uoms.error)}
            emptyMessage="No units of measure found."
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label={t("inventory.quantity")}>
              <Input
                inputMode="decimal"
                placeholder={t("common.quantity")}
                value={movement.quantity}
                onChange={(e) => setMovement({ ...movement, quantity: e.target.value })}
              />
            </Field>
            {movement.movement_type === "receipt" && (
              <Field label={t("inventory.unitCost")}>
                <Input
                  inputMode="decimal"
                  placeholder={t("common.unitCost")}
                  value={movement.unit_cost}
                  onChange={(e) => setMovement({ ...movement, unit_cost: e.target.value })}
                />
              </Field>
            )}
          </div>
          <Button className="w-40" disabled={post.isPending || !canPost} onClick={() => post.mutate()}>
            {post.isPending ? t("inventory.posting") : t("inventory.post")}
          </Button>
          {post.error && <InlineError error={post.error} />}
        </div>
      </Section>
    </div>
  );
}
