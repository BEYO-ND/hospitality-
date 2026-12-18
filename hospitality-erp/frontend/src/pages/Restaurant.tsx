import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { addOrderLine, cancelOrder, completeOrder, createOrder, listOrders, submitOrder } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { DataTable } from "../components/ui/data-table";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";
import { ConfirmDialog } from "../components/ui/confirm-dialog";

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

  const orders = useQuery({ queryKey: ["orders"], queryFn: () => listOrders(token) });
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["orders"] });

  const create = useMutation({ mutationFn: () => createOrder(token, order), onSuccess: invalidate });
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
  const submit = useMutation({
    mutationFn: () => submitOrder(token, selected!),
    onSuccess: invalidate,
    onError: onActionError,
  });
  const complete = useMutation({
    mutationFn: () => completeOrder(token, selected!),
    onSuccess: invalidate,
    onError: onActionError,
  });
  const cancel = useMutation({
    mutationFn: () => cancelOrder(token, selected!),
    onSuccess: invalidate,
    onError: onActionError,
  });

  const selectedOrder = (orders.data ?? []).find((row) => row.id === selected);
  const mutationError = create.error ?? addLine.error ?? submit.error ?? complete.error ?? cancel.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Restaurant</h2>
      {mutationError && <p className="text-sm text-red-700">{mutationError.message}</p>}

      <DataTable
        columns={[
          {
            key: "order_number",
            header: "Number",
            sortable: true,
            render: (row) => <span className="font-mono">{row.order_number}</span>,
          },
          {
            key: "status_code",
            header: "Status",
            sortable: true,
            render: (row) => <StatusBadge status={row.status_code} />,
          },
          { key: "total_amount", header: "Total", sortable: true, render: (row) => formatMoney(row.total_amount) },
        ]}
        rows={orders.data ?? []}
        rowKey={(row) => row.id}
        loading={orders.isLoading}
        searchable
        onRowClick={(row) => setSelected(row.id)}
        rowError={(row) =>
          failedOrder === row.id ? ((complete.error ?? cancel.error ?? submit.error)?.message ?? null) : null
        }
        emptyTitle="No orders yet"
        emptyDescription="Create the first order below."
      />

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New order</h3>
        <Input
          placeholder="Property ID"
          value={order.property_id}
          onChange={(e) => setOrder({ ...order, property_id: e.target.value })}
        />
        <Input
          placeholder="Outlet ID"
          value={order.outlet_id}
          onChange={(e) => setOrder({ ...order, outlet_id: e.target.value })}
        />
        <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
          Create order
        </Button>
      </div>

      {selectedOrder && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">
            Selected <code className="rounded bg-gray-100 px-1">{selectedOrder.order_number}</code> ·{" "}
            {selectedOrder.status_code}
          </h3>
          <div className="flex flex-wrap items-end gap-2">
            <Input
              placeholder="Menu item ID"
              value={line.menu_item_id}
              onChange={(e) => setLine({ ...line, menu_item_id: e.target.value })}
            />
            <Input
              placeholder="Quantity"
              className="w-28"
              value={line.quantity}
              onChange={(e) => setLine({ ...line, quantity: e.target.value })}
            />
            <Button
              variant="secondary"
              disabled={!line.menu_item_id}
              onClick={() => {
                setDraftLines([...draftLines, line]);
                setLine({ menu_item_id: "", quantity: "1" });
              }}
            >
              Add to draft
            </Button>
          </div>
          {draftLines.length > 0 && (
            <ul className="grid gap-1 rounded-control border border-line p-2 text-sm">
              {draftLines.map((item, index) => (
                <li key={`${item.menu_item_id}-${index}`} className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs">
                    {item.menu_item_id} × {item.quantity}
                  </span>
                  <Button
                    variant="ghost"
                    aria-label={`Remove draft line ${index + 1}`}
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
              disabled={addLine.isPending || draftLines.length === 0}
              onClick={() => addLine.mutate()}
            >
              {addLine.isPending ? "Posting..." : `Submit ${draftLines.length || ""} line(s)`}
            </Button>
            <Button variant="secondary" disabled={submit.isPending} onClick={() => submit.mutate()}>
              Submit to kitchen
            </Button>
            <Button variant="secondary" disabled={complete.isPending} onClick={() => complete.mutate()}>
              Complete
            </Button>
            <Button variant="secondary" disabled={cancel.isPending} onClick={() => setConfirmCancel(true)}>
              Cancel
            </Button>
          </div>
        </div>
      )}
      <ConfirmDialog
        open={confirmCancel}
        title="Cancel this order?"
        description="A cancelled order cannot be reopened."
        confirmLabel="Cancel order"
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
