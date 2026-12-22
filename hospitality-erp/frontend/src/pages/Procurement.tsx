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
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";

type PurchaseRequest = Awaited<ReturnType<typeof listPurchaseRequests>>[number];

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
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["purchase-requests"] });
      const previous = queryClient.getQueryData<PurchaseRequest[]>(["purchase-requests"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<PurchaseRequest[]>(["purchase-requests"], (rows = []) => [
        { id: tempId, request_number: "PR-...", status: "draft" } as PurchaseRequest,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: PurchaseRequest[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["purchase-requests"], context.previous);
      }
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<PurchaseRequest[]>(["purchase-requests"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? row : item)),
      );
      setRequest(emptyRequest);
      setSelectedRequest(row.id);
    },
    onSettled: invalidate,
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
    <div className="grid gap-6">
      <PageHeader title={t("procurement.title")} subtitle={t("procurement.subtitle")} />
      {error && <InlineError error={error} />}

      <Section title={t("procurement.requests")}>
        <div id="purchase-requests">
          <DataTable
            storageKey="procurement-requests"
            caption={t("procurement.requests")}
            columns={[
              {
                key: "request_number",
                header: t("common.number"),
                sortable: true,
                render: (row) => <span className="font-mono">{row.request_number}</span>,
              },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "select",
                header: t("common.select"),
                render: (row) => (
                  <Button variant="ghost" onClick={() => setSelectedRequest(row.id)}>
                    {selectedRequest === row.id ? t("common.selected") : t("common.select")}
                  </Button>
                ),
              },
            ]}
            rows={requests.data ?? []}
            rowKey={(row) => row.id}
            loading={requests.isLoading}
            searchable
            emptyTitle={t("procurement.emptyRequests")}
            emptyDescription={t("procurement.emptyRequestsDescription")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("new-request")}>
                {t("procurement.createRequest")}
              </Button>
            }
          />
        </div>
      </Section>

      <Section title={t("procurement.orders")}>
        <DataTable
          storageKey="procurement-orders"
          caption={t("procurement.orders")}
          columns={[
            {
              key: "order_number",
              header: t("common.number"),
              sortable: true,
              render: (row) => <span className="font-mono">{row.order_number}</span>,
            },
            { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
            {
              key: "issue",
              header: t("common.select"),
              render: (row) => (
                <Button
                  variant="ghost"
                  onClick={() => issue.mutate(row.id)}
                  disabled={issue.isPending || row.status === "issued"}
                >
                  {t("procurement.issue")}
                </Button>
              ),
            },
          ]}
          rows={orders.data ?? []}
          rowKey={(row) => row.id}
          loading={orders.isLoading}
          searchable
          emptyTitle={t("procurement.emptyOrders")}
          emptyDescription={t("procurement.emptyOrdersDescription")}
          emptyAction={
            <Button variant="secondary" onClick={() => scrollToSection("purchase-requests")}>
              {t("procurement.requests")}
            </Button>
          }
        />
      </Section>

      <Section title={t("procurement.newRequest")}>
        <div id="new-request" className="grid max-w-xl gap-3">
          <Input
            placeholder={t("common.propertyId")}
            value={request.property_id}
            onChange={(e) => setRequest({ ...request, property_id: e.target.value })}
          />
          <Input
            placeholder={t("procurement.lineDescription")}
            value={request.description}
            onChange={(e) => setRequest({ ...request, description: e.target.value })}
          />
          <Input
            placeholder={t("common.quantity")}
            value={request.quantity}
            onChange={(e) => setRequest({ ...request, quantity: e.target.value })}
          />
          <Input
            placeholder={t("procurement.estimatedUnitCost")}
            value={request.estimated_unit_cost}
            onChange={(e) => setRequest({ ...request, estimated_unit_cost: e.target.value })}
          />
          <Input
            placeholder={t("procurement.inventoryItemId")}
            value={request.inventory_item_id}
            onChange={(e) => setRequest({ ...request, inventory_item_id: e.target.value })}
          />
          <Input
            placeholder={t("procurement.uomId")}
            value={request.uom_id}
            onChange={(e) => setRequest({ ...request, uom_id: e.target.value })}
          />
          <Button className="w-40" disabled={create.isPending} onClick={() => create.mutate()}>
            {t("procurement.createRequest")}
          </Button>
        </div>
      </Section>

      {selected && (
        <Section
          title={
            <span className="flex flex-wrap items-center gap-2">
              {t("common.selected")} <code>{selected.request_number}</code> · {selected.status}
            </span>
          }
        >
          <div className="grid max-w-xl gap-3">
            <div className="flex flex-wrap gap-2">
              <Button variant="secondary" onClick={() => submit.mutate()} disabled={submit.isPending}>
                {t("procurement.submit")}
              </Button>
              <Button variant="secondary" onClick={() => approve.mutate("approved")} disabled={approve.isPending}>
                {t("procurement.approve")}
              </Button>
              <Button variant="secondary" onClick={() => approve.mutate("rejected")} disabled={approve.isPending}>
                {t("procurement.reject")}
              </Button>
            </div>
            <Input
              placeholder={t("procurement.supplierId")}
              value={order.supplier_id}
              onChange={(e) => setOrder({ ...order, supplier_id: e.target.value })}
            />
            <Input
              placeholder={t("procurement.legalEntityId")}
              value={order.legal_entity_id}
              onChange={(e) => setOrder({ ...order, legal_entity_id: e.target.value })}
            />
            <Button className="w-52" onClick={() => toOrder.mutate()} disabled={toOrder.isPending}>
              {t("procurement.createOrder")}
            </Button>
          </div>
        </Section>
      )}
    </div>
  );
}
