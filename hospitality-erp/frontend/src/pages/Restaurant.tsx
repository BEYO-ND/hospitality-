import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  addOrderLine,
  cancelOrder,
  completeOrder,
  createMenuItem,
  createOrder,
  listMenuItems,
  listOrders,
  listOutlets,
  listProperties,
  submitOrder,
} from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { EntitySelect } from "../components/ui/entity-select";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { PageHeader } from "../components/layout/page";
import { Input } from "../components/ui/input";
import { DataTable } from "../components/ui/data-table";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { formatMoney } from "../lib/format";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { toast } from "../components/ui/toast";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { t } from "../i18n/messages";
import { CopyText } from "../components/ui/copy-text";
import { scrollToSection } from "../lib/scroll-to-section";

interface Props {
  token: string;
}

export function Restaurant({ token }: Props) {
  const queryClient = useQueryClient();
  const [order, setOrder] = useState({
    property_id: "",
    outlet_id: "",
    order_type: "dine_in",
    customer_type: "external_customer",
  });
  const [selected, setSelected] = useState<string | null>(null);
  const [line, setLine] = useState({ menu_item_id: "", quantity: "1" });
  const [draftLines, setDraftLines] = useState<{ menu_item_id: string; quantity: string }[]>([]);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [failedOrder, setFailedOrder] = useState<string | null>(null);
  const [newItem, setNewItem] = useState({ code: "", name: "", price: "", property_id: "", outlet_id: "" });

  const orders = useQuery({ queryKey: ["orders"], queryFn: () => listOrders(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const outlets = useQuery({ queryKey: ["outlets"], queryFn: () => listOutlets(token) });
  const menuItems = useQuery({ queryKey: ["menu-items"], queryFn: () => listMenuItems(token) });

  const menuItemLabel = (id: string) => {
    const item = (menuItems.data ?? []).find((m) => m.id === id);
    return item ? item.name : id;
  };
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["orders"] });

  const create = useMutation({
    mutationFn: () => createOrder(token, order),
    // Optimistic insert, reconciled with the server row.
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["orders"] });
      const previous = queryClient.getQueryData<Awaited<ReturnType<typeof listOrders>>>(["orders"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<Awaited<ReturnType<typeof listOrders>>>(["orders"], (rows = []) => [
        {
          id: tempId,
          order_number: "ORD-...",
          status_code: "draft",
          total_amount: "0",
        } as (typeof rows)[number],
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (
      error: Error,
      _variables: void,
      context: { previous?: Awaited<ReturnType<typeof listOrders>> } | undefined,
    ) => {
      if (context?.previous) {
        queryClient.setQueryData(["orders"], context.previous);
      }
      toast(error.message, "error");
    },
    onSuccess: (created, _variables, context) => {
      queryClient.setQueryData<Awaited<ReturnType<typeof listOrders>>>(["orders"], (rows = []) =>
        rows.map((row) => (row.id === context?.tempId ? created : row)),
      );
    },
    onSettled: invalidate,
  });
  const createItem = useMutation({
    mutationFn: () =>
      createMenuItem(token, {
        code: newItem.code.trim(),
        name: newItem.name.trim(),
        property_id: newItem.property_id,
        outlet_id: newItem.outlet_id,
        price: newItem.price.trim() || undefined,
      }),
    onSuccess: () => {
      setNewItem({ code: "", name: "", price: "", property_id: "", outlet_id: "" });
      toast(t("restaurant.itemCreated"), "success");
      void queryClient.invalidateQueries({ queryKey: ["menu-items"] });
    },
    onError: (error: Error) => {
      toast(error.message, "error");
    },
  });
  const addLine = useMutation({
    mutationFn: async () => {
      for (const [index, item] of draftLines.entries()) {
        await addOrderLine(token, selected!, { ...item, idempotency_key: `ui-${Date.now()}-${index}` });
      }
    },
    onSuccess: () => {
      setDraftLines([]);
      invalidate();
    },
  });
  const onActionError = () => setFailedOrder(selected);
  // Optimistic status change: the row updates immediately and rolls back on failure.
  const optimisticStatus = (nextStatus: string) => ({
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["orders"] });
      const previous = queryClient.getQueryData<Awaited<ReturnType<typeof listOrders>>>(["orders"]);
      queryClient.setQueryData<Awaited<ReturnType<typeof listOrders>>>(["orders"], (rows) =>
        rows?.map((row) => (row.id === selected ? { ...row, status_code: nextStatus } : row)),
      );
      return { previous };
    },
    onError: (
      _error: Error,
      _variables: void,
      context: { previous?: Awaited<ReturnType<typeof listOrders>> } | undefined,
    ) => {
      if (context?.previous) {
        queryClient.setQueryData(["orders"], context.previous);
      }
      onActionError();
    },
    onSettled: invalidate,
  });
  const submit = useMutation({
    mutationFn: () => submitOrder(token, selected!),
    ...optimisticStatus("submitted"),
  });
  const complete = useMutation({
    mutationFn: () => completeOrder(token, selected!),
    ...optimisticStatus("completed"),
  });
  const cancel = useMutation({
    mutationFn: () => cancelOrder(token, selected!),
    ...optimisticStatus("cancelled"),
  });

  useUnsavedChanges(
    draftLines.length > 0 ||
      line.menu_item_id !== "" ||
      order.property_id !== "" ||
      order.outlet_id !== "" ||
      newItem.code !== "" ||
      newItem.name !== "" ||
      newItem.price !== "" ||
      newItem.property_id !== "" ||
      newItem.outlet_id !== "",
  );
  const selectedOrder = (orders.data ?? []).find((row) => row.id === selected);
  const orderStatus = selectedOrder?.status_code;
  const canSubmit = orderStatus === "open";
  const canComplete = orderStatus === "submitted" || orderStatus === "in_kitchen" || orderStatus === "ready";
  const canCancel =
    orderStatus !== undefined && !["completed", "cancelled", "voided"].includes(orderStatus);
  const orderActionPending =
    addLine.isPending || submit.isPending || complete.isPending || cancel.isPending;
  const mutationError = create.error ?? submit.error ?? complete.error ?? cancel.error;

  return (
    <section className="grid gap-6">
      <PageHeader
        title={t("restaurant.title")}
        subtitle={t("restaurant.subtitle")}
        actions={<Button onClick={() => scrollToSection("new-order")}>{t("restaurant.createOrder")}</Button>}
      />
      {mutationError && <InlineError error={mutationError} />}
      {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
      {outlets.error && <InlineError error={outlets.error} onRetry={() => void outlets.refetch()} />}

      <StatusLegend statuses={["open", "submitted", "in_kitchen", "ready", "completed", "cancelled"]} className="mb-1" />
      {orders.error ? (
        <ErrorState message={orders.error.message} onRetry={() => void orders.refetch()} />
      ) : (
        <DataTable
          storageKey="restaurant-orders"
          columns={[
            {
              key: "order_number",
              header: t("common.number"),
              sortable: true,
              render: (row) => <CopyText value={row.order_number} />,
            },
            {
              key: "status_code",
              header: t("common.status"),
              sortable: true,
              render: (row) => <StatusBadge status={row.status_code} />,
            },
            {
              key: "total_amount",
              header: t("common.total"),
              sortable: true,
              render: (row) => formatMoney(row.total_amount),
            },
          ]}
          caption={t("restaurant.orders")}
          rows={orders.data ?? []}
          rowKey={(row) => row.id}
          loading={orders.isLoading}
          searchable
          onRowClick={(row) => setSelected(row.id)}
          rowError={(row) =>
            failedOrder === row.id ? ((complete.error ?? cancel.error ?? submit.error)?.message ?? null) : null
          }
          emptyTitle={t("restaurant.emptyTitle")}
          emptyDescription={t("restaurant.emptyDescription")}
          emptyAction={
            <Button variant="secondary" onClick={() => scrollToSection("new-order")}>
              {t("restaurant.createOrder")}
            </Button>
          }
        />
      )}

      <div id="new-order" className="grid max-w-xl gap-3">
        <h2 className="text-base font-semibold">{t("restaurant.newOrder")}</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="grid gap-1">
            <span className="text-sm font-medium">{t("common.property")}</span>
            <EntitySelect
              label={t("common.property")}
              options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
              value={order.property_id}
              onChange={(property_id) => setOrder({ ...order, property_id, outlet_id: "" })}
              disabled={properties.isLoading}
              emptyMessage={properties.error ? "Properties could not be loaded." : "No properties found."}
              emptyAction={
                properties.error ? undefined : (
                  <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a>
                )
              }
            />
          </div>
          <div className="grid gap-1">
            <span className="text-sm font-medium">{t("restaurant.outlet")}</span>
            <EntitySelect
              label={t("restaurant.outlet")}
              options={(outlets.data ?? [])
                .filter((o) => !order.property_id || o.property_id === order.property_id)
                .map((o) => ({ value: o.id, label: o.name, description: o.code }))}
              value={order.outlet_id}
              onChange={(outlet_id) => setOrder({ ...order, outlet_id })}
              disabled={outlets.isLoading || !order.property_id}
              emptyMessage={
                outlets.error
                  ? "Outlets could not be loaded."
                  : order.property_id
                    ? "No outlets found for this property."
                    : "Select a property first."
              }
              emptyAction={
                outlets.error || !order.property_id ? undefined : (
                  <span className="text-muted">
                    No outlets are configured for this property yet. Contact an administrator to configure outlets.
                  </span>
                )
              }
            />
          </div>
        </div>
        <Button
          className="w-40"
          disabled={create.isPending || !order.property_id || !order.outlet_id}
          onClick={() => create.mutate()}
        >
          {t("restaurant.createOrder")}
        </Button>
      </div>

      <div id="new-item" className="grid max-w-xl gap-3">
        <h2 className="text-base font-semibold">{t("restaurant.newItem")}</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label={t("common.code")}>
            <Input
              placeholder={t("common.code")}
              value={newItem.code}
              onChange={(event) => setNewItem({ ...newItem, code: event.target.value })}
            />
          </Field>
          <Field label={t("common.name")}>
            <Input
              placeholder={t("common.name")}
              value={newItem.name}
              onChange={(event) => setNewItem({ ...newItem, name: event.target.value })}
            />
          </Field>
          <Field label={t("common.price")}>
            <Input
              placeholder={t("common.price")}
              type="number"
              inputMode="decimal"
              min="0"
              step="0.01"
              value={newItem.price}
              onChange={(event) => setNewItem({ ...newItem, price: event.target.value })}
            />
          </Field>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="grid gap-1">
            <span className="text-sm font-medium">{t("common.property")}</span>
            <EntitySelect
              label={t("common.property")}
              options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
              value={newItem.property_id}
              onChange={(property_id) => setNewItem({ ...newItem, property_id, outlet_id: "" })}
              disabled={properties.isLoading}
              emptyMessage={properties.error ? "Properties could not be loaded." : "No properties found."}
              emptyAction={
                properties.error ? undefined : (
                  <a href="#properties" className="font-medium text-brand-strong underline">Create a property</a>
                )
              }
            />
          </div>
          <div className="grid gap-1">
            <span className="text-sm font-medium">{t("restaurant.outlet")}</span>
            <EntitySelect
              label={t("restaurant.outlet")}
              options={(outlets.data ?? [])
                .filter((o) => !newItem.property_id || o.property_id === newItem.property_id)
                .map((o) => ({ value: o.id, label: o.name, description: o.code }))}
              value={newItem.outlet_id}
              onChange={(outlet_id) => setNewItem({ ...newItem, outlet_id })}
              disabled={outlets.isLoading || !newItem.property_id}
              emptyMessage={
                outlets.error
                  ? "Outlets could not be loaded."
                  : newItem.property_id
                    ? "No outlets found for this property."
                    : "Select a property first."
              }
              emptyAction={
                outlets.error || !newItem.property_id ? undefined : (
                  <span className="text-muted">
                    No outlets are configured for this property yet. Contact an administrator to configure outlets.
                  </span>
                )
              }
            />
          </div>
        </div>
        <Button
          className="w-40"
          disabled={createItem.isPending || !newItem.code.trim() || !newItem.name.trim() || !newItem.property_id || !newItem.outlet_id}
          onClick={() => createItem.mutate()}
        >
          {t("restaurant.createItem")}
        </Button>
        {createItem.error && <InlineError error={createItem.error} />}
      </div>

      {selectedOrder && (
        <div className="grid max-w-xl gap-3">
          <h2 className="flex flex-wrap items-center gap-2 text-base font-semibold">
            <span>{t("common.selected")}</span>
            <CopyText value={selectedOrder.order_number} />
            <StatusBadge status={selectedOrder.status_code} />
          </h2>
          {menuItems.error && <InlineError error={menuItems.error} onRetry={() => void menuItems.refetch()} />}
          <div className="grid gap-3 sm:grid-cols-2 sm:items-end">
            <div className="grid gap-1">
              <span className="text-sm font-medium">{t("restaurant.menuItem")}</span>
              <EntitySelect
                label={t("restaurant.menuItem")}
                options={(menuItems.data ?? []).map((m) => ({
                  value: m.id,
                  label: m.name,
                  description: m.code,
                }))}
                value={line.menu_item_id}
                onChange={(menu_item_id) => setLine({ ...line, menu_item_id })}
                disabled={menuItems.isLoading || !canSubmit}
                emptyMessage={menuItems.error ? "Menu items could not be loaded." : "No menu items found."}
              />
            </div>
            <Field label={t("common.quantity")}>
              <Input
                type="number"
                inputMode="decimal"
                min="0.01"
                step="0.01"
                placeholder={t("common.quantity")}
                value={line.quantity}
                disabled={!canSubmit}
                onChange={(e) => setLine({ ...line, quantity: e.target.value })}
              />
            </Field>
          </div>
          <Button
            variant="secondary"
            className="w-40"
            disabled={!line.menu_item_id || !canSubmit}
            onClick={() => {
              setDraftLines([...draftLines, line]);
              setLine({ menu_item_id: "", quantity: "1" });
            }}
          >
            {t("restaurant.addToDraft")}
          </Button>
          {draftLines.length > 0 && (
            <ul className="grid gap-1 rounded-control border border-line p-2 text-sm">
              {draftLines.map((item, index) => (
                <li key={`${item.menu_item_id}-${index}`} className="flex items-center justify-between gap-2">
                  <span className="text-xs">
                    {menuItemLabel(item.menu_item_id)} × {item.quantity}
                  </span>
                  <Button
                    variant="ghost"
                    className="min-h-10"
                    aria-label={t("restaurant.removeLine", { line: index + 1 })}
                    onClick={() => setDraftLines(draftLines.filter((_, position) => position !== index))}
                  >
                    ✕
                  </Button>
                </li>
              ))}
            </ul>
          )}
          <div className="flex flex-wrap gap-2">
            <Button
              variant="secondary"
              disabled={orderActionPending || !canSubmit || draftLines.length === 0}
              onClick={() => addLine.mutate()}
            >
              {addLine.isPending ? t("restaurant.posting") : t("restaurant.submitLines", { count: draftLines.length })}
            </Button>
            <Button variant="secondary" disabled={orderActionPending || !canSubmit} onClick={() => submit.mutate()}>
              {t("restaurant.submitToKitchen")}
            </Button>
            <Button variant="secondary" disabled={orderActionPending || !canComplete} onClick={() => complete.mutate()}>
              {t("common.complete")}
            </Button>
            <Button variant="secondary" disabled={orderActionPending || !canCancel} onClick={() => setConfirmCancel(true)}>
              {t("common.cancel")}
            </Button>
          </div>
          {addLine.error && <InlineError error={addLine.error} />}
        </div>
      )}
      <ConfirmDialog
        open={confirmCancel}
        title={t("restaurant.cancelConfirmTitle", { number: selectedOrder?.order_number ?? "" })}
        description={t("restaurant.cancelConfirmDescription")}
        confirmLabel={t("restaurant.cancelOrder")}
        confirmVariant="danger"
        busy={cancel.isPending}
        onCancel={() => setConfirmCancel(false)}
        onConfirm={() => {
          cancel.mutate();
          setConfirmCancel(false);
        }}
      />
    </section>
  );
}
