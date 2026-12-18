import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { listStockBalances, listStockMovements, postStockMovement } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { formatMoney } from "../lib/format";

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
    onSuccess: () => {
      setMovement(emptyMovement);
      void queryClient.invalidateQueries({ queryKey: ["stock-balances"] });
      void queryClient.invalidateQueries({ queryKey: ["stock-movements"] });
    },
  });

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Inventory</h2>

      <div>
        <h3 className="mb-1 text-base font-semibold">Balances</h3>
        {balances.error && <p className="text-sm text-red-700">{balances.error.message}</p>}
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Item</th>
              <th className="py-2 pr-3">Warehouse</th>
              <th className="py-2 pr-3">Quantity</th>
              <th className="py-2">Average cost</th>
            </tr>
          </thead>
          <tbody>
            {(balances.data ?? []).map((row) => (
              <tr key={`${row.item_id}-${row.warehouse_id}`} className="border-b border-gray-100">
                <td className="py-1 pr-3 font-mono text-xs">{row.item_id}</td>
                <td className="py-1 pr-3 font-mono text-xs">{row.warehouse_id}</td>
                <td className="py-1 pr-3">{row.quantity}</td>
                <td className="py-1">{row.average_cost}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div>
        <h3 className="mb-1 text-base font-semibold">Recent movements</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Type</th>
              <th className="py-2 pr-3">Quantity</th>
              <th className="py-2">Unit cost</th>
            </tr>
          </thead>
          <tbody>
            {(movements.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-1 pr-3">{row.movement_type}</td>
                <td className="py-1 pr-3">{row.quantity}</td>
                <td className="py-1">{formatMoney(row.unit_cost)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">Post movement</h3>
        <label className="grid gap-1 text-sm font-medium">
          Type
          <select
            className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm"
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
          placeholder="Property ID"
          value={movement.property_id}
          onChange={(e) => setMovement({ ...movement, property_id: e.target.value })}
        />
        <Input
          placeholder="Item ID"
          value={movement.item_id}
          onChange={(e) => setMovement({ ...movement, item_id: e.target.value })}
        />
        <Input
          placeholder="Warehouse ID"
          value={movement.warehouse_id}
          onChange={(e) => setMovement({ ...movement, warehouse_id: e.target.value })}
        />
        <Input
          placeholder="UoM ID"
          value={movement.uom_id}
          onChange={(e) => setMovement({ ...movement, uom_id: e.target.value })}
        />
        <Input
          placeholder="Quantity"
          value={movement.quantity}
          onChange={(e) => setMovement({ ...movement, quantity: e.target.value })}
        />
        {movement.movement_type === "receipt" && (
          <Input
            placeholder="Unit cost"
            value={movement.unit_cost}
            onChange={(e) => setMovement({ ...movement, unit_cost: e.target.value })}
          />
        )}
        <Button className="w-40" disabled={post.isPending} onClick={() => post.mutate()}>
          {post.isPending ? "Posting..." : "Post"}
        </Button>
        {post.error && <p className="text-sm text-red-700">{post.error.message}</p>}
      </div>
    </section>
  );
}
