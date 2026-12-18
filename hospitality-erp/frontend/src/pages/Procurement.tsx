import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  approvePurchaseRequest,
  createPurchaseRequest,
  issuePurchaseOrder,
  listPurchaseOrders,
  listPurchaseRequests,
  orderFromRequest,
  submitPurchaseRequest,
} from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";

interface Props {
  token: string;
}

const emptyRequest = {
  property_id: "",
  description: "",
  quantity: "1",
  estimated_unit_cost: "0",
  inventory_item_id: "",
  uom_id: "",
};

const emptyOrder = { supplier_id: "", legal_entity_id: "" };

export function Procurement({ token }: Props) {
  const queryClient = useQueryClient();
  const [selectedRequest, setSelectedRequest] = useState<string | null>(null);
  const [request, setRequest] = useState(emptyRequest);
  const [order, setOrder] = useState(emptyOrder);

  const requests = useQuery({ queryKey: ["purchase-requests"], queryFn: () => listPurchaseRequests(token) });
  const orders = useQuery({ queryKey: ["purchase-orders"], queryFn: () => listPurchaseOrders(token) });
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["purchase-requests"] });
    void queryClient.invalidateQueries({ queryKey: ["purchase-orders"] });
  };

  const create = useMutation({
    mutationFn: () =>
      createPurchaseRequest(token, {
        property_id: request.property_id,
        lines: [
          {
            description: request.description,
            quantity: request.quantity,
            estimated_unit_cost: request.estimated_unit_cost,
            inventory_item_id: request.inventory_item_id || undefined,
            uom_id: request.uom_id || undefined,
          },
        ],
      }),
    onSuccess: (row) => {
      setRequest(emptyRequest);
      setSelectedRequest(row.id);
      invalidate();
    },
  });
  const submit = useMutation({
    mutationFn: () => submitPurchaseRequest(token, selectedRequest!),
    onSuccess: invalidate,
  });
  const approve = useMutation({
    mutationFn: (decision: "approved" | "rejected") => approvePurchaseRequest(token, selectedRequest!, decision),
    onSuccess: invalidate,
  });
  const toOrder = useMutation({
    mutationFn: () => orderFromRequest(token, selectedRequest!, order),
    onSuccess: invalidate,
  });
  const issue = useMutation({
    mutationFn: (orderId: string) => issuePurchaseOrder(token, orderId),
    onSuccess: invalidate,
  });

  const selected = (requests.data ?? []).find((row) => row.id === selectedRequest);
  const error = create.error ?? submit.error ?? approve.error ?? toOrder.error ?? issue.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Procurement</h2>
      {error && <p className="text-sm text-red-700">{error.message}</p>}

      <div>
        <h3 className="mb-1 text-base font-semibold">Purchase requests</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Number</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2">Select</th>
            </tr>
          </thead>
          <tbody>
            {(requests.data ?? []).map((row) => (
              <tr key={row.id} className={`border-b border-gray-100 ${selectedRequest === row.id ? "bg-blue-50" : ""}`}>
                <td className="py-2 pr-3 font-mono">{row.request_number}</td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2">
                  <Button variant="ghost" onClick={() => setSelectedRequest(row.id)}>
                    {selectedRequest === row.id ? "Selected" : "Select"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div>
        <h3 className="mb-1 text-base font-semibold">Purchase orders</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Number</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2">Select</th>
            </tr>
          </thead>
          <tbody>
            {(orders.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3 font-mono">{row.order_number}</td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2">
                  <Button variant="ghost" onClick={() => issue.mutate(row.id)} disabled={row.status === "issued"}>
                    Issue
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New purchase request</h3>
        <Input
          placeholder="Property ID"
          value={request.property_id}
          onChange={(e) => setRequest({ ...request, property_id: e.target.value })}
        />
        <Input
          placeholder="Line description"
          value={request.description}
          onChange={(e) => setRequest({ ...request, description: e.target.value })}
        />
        <Input
          placeholder="Quantity"
          value={request.quantity}
          onChange={(e) => setRequest({ ...request, quantity: e.target.value })}
        />
        <Input
          placeholder="Estimated unit cost"
          value={request.estimated_unit_cost}
          onChange={(e) => setRequest({ ...request, estimated_unit_cost: e.target.value })}
        />
        <Input
          placeholder="Inventory item ID (optional)"
          value={request.inventory_item_id}
          onChange={(e) => setRequest({ ...request, inventory_item_id: e.target.value })}
        />
        <Input
          placeholder="UoM ID (optional)"
          value={request.uom_id}
          onChange={(e) => setRequest({ ...request, uom_id: e.target.value })}
        />
        <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
          Create request
        </Button>
      </div>

      {selected && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">
            Selected <code className="rounded bg-gray-100 px-1">{selected.request_number}</code> · {selected.status}
          </h3>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" onClick={() => submit.mutate()} disabled={submit.isPending}>
              Submit
            </Button>
            <Button variant="secondary" onClick={() => approve.mutate("approved")} disabled={approve.isPending}>
              Approve
            </Button>
            <Button variant="secondary" onClick={() => approve.mutate("rejected")} disabled={approve.isPending}>
              Reject
            </Button>
          </div>
          <Input
            placeholder="Supplier ID"
            value={order.supplier_id}
            onChange={(e) => setOrder({ ...order, supplier_id: e.target.value })}
          />
          <Input
            placeholder="Legal entity ID"
            value={order.legal_entity_id}
            onChange={(e) => setOrder({ ...order, legal_entity_id: e.target.value })}
          />
          <Button className="w-52" onClick={() => toOrder.mutate()} disabled={toOrder.isPending}>
            Create order from request
          </Button>
        </div>
      )}
    </section>
  );
}
