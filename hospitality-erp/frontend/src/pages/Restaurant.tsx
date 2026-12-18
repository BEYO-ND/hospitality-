import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { addOrderLine, cancelOrder, completeOrder, createOrder, listOrders, submitOrder } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { StatusBadge } from "../components/ui/badge";
import { formatMoney } from "../lib/format";

interface Props {
  token: string;
}

export function Restaurant({ token }: Props) {
  const queryClient = useQueryClient();
  const [order, setOrder] = useState({ property_id: "", outlet_id: "", order_type: "dine_in", customer_type: "external_customer" });
  const [selected, setSelected] = useState<string | null>(null);
  const [line, setLine] = useState({ menu_item_id: "", quantity: "1" });
  const [confirmCancel, setConfirmCancel] = useState(false);

  const orders = useQuery({ queryKey: ["orders"], queryFn: () => listOrders(token) });
  const invalidate = () => void queryClient.invalidateQueries({ queryKey: ["orders"] });

  const create = useMutation({ mutationFn: () => createOrder(token, order), onSuccess: invalidate });
  const addLine = useMutation({
    mutationFn: () =>
      addOrderLine(token, selected!, { ...line, idempotency_key: `ui-${Date.now()}` }),
    onSuccess: invalidate,
  });
  const submit = useMutation({ mutationFn: () => submitOrder(token, selected!), onSuccess: invalidate });
  const complete = useMutation({ mutationFn: () => completeOrder(token, selected!), onSuccess: invalidate });
  const cancel = useMutation({ mutationFn: () => cancelOrder(token, selected!), onSuccess: invalidate });

  const selectedOrder = (orders.data ?? []).find((row) => row.id === selected);
  const mutationError = create.error ?? addLine.error ?? submit.error ?? complete.error ?? cancel.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Restaurant</h2>
      {mutationError && <p className="text-sm text-red-700">{mutationError.message}</p>}

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Number</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2 pr-3">Total</th>
              <th className="py-2">Select</th>
            </tr>
          </thead>
          <tbody>
            {(orders.data ?? []).map((row) => (
              <tr key={row.id} className={`border-b border-gray-100 ${selected === row.id ? "bg-blue-50" : ""}`}>
                <td className="py-2 pr-3 font-mono">{row.order_number}</td>
                <td className="py-2 pr-3"><StatusBadge status={row.status_code} /></td>
                <td className="py-2 pr-3">{formatMoney(row.total_amount)}</td>
                <td className="py-2">
                  <Button variant="ghost" onClick={() => setSelected(row.id)}>
                    {selected === row.id ? "Selected" : "Select"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New order</h3>
        <Input placeholder="Property ID" value={order.property_id} onChange={(e) => setOrder({ ...order, property_id: e.target.value })} />
        <Input placeholder="Outlet ID" value={order.outlet_id} onChange={(e) => setOrder({ ...order, outlet_id: e.target.value })} />
        <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
          Create order
        </Button>
      </div>

      {selectedOrder && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">
            Selected <code className="rounded bg-gray-100 px-1">{selectedOrder.order_number}</code> · {selectedOrder.status_code}
          </h3>
          <Input placeholder="Menu item ID" value={line.menu_item_id} onChange={(e) => setLine({ ...line, menu_item_id: e.target.value })} />
          <Input placeholder="Quantity" value={line.quantity} onChange={(e) => setLine({ ...line, quantity: e.target.value })} />
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" disabled={addLine.isPending} onClick={() => addLine.mutate()}>
              Add line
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
