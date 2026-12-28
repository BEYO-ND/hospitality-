import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  approvePurchaseRequest,
  createPurchaseRequest,
  issuePurchaseOrder,
  listInventoryItems,
  listLegalEntities,
  listProperties,
  listPurchaseOrders,
  listPurchaseRequests,
  listSuppliers,
  listUoms,
  orderFromRequest,
  submitPurchaseRequest,
} from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { EntitySelect } from "../components/ui/entity-select";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { StatusLegend } from "../components/ui/status-legend";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { t } from "../i18n/messages";
import { errorMessage } from "../lib/error-copy";
import { CopyText } from "../components/ui/copy-text";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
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

  useUnsavedChanges(
    !!request.property_id || !!request.description || (request.quantity && request.quantity !== "1") || (request.estimated_unit_cost && request.estimated_unit_cost !== "0") ||
    !!order.supplier_id || !!order.legal_entity_id,
  );

  const requests = useQuery({ queryKey: ["purchase-requests"], queryFn: () => listPurchaseRequests(token) });
  const orders = useQuery({ queryKey: ["purchase-orders"], queryFn: () => listPurchaseOrders(token) });
  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const items = useQuery({ queryKey: ["inventory-items"], queryFn: () => listInventoryItems(token) });
  const uoms = useQuery({ queryKey: ["uoms"], queryFn: () => listUoms(token) });
  const suppliers = useQuery({ queryKey: ["suppliers"], queryFn: () => listSuppliers(token) });
  const legalEntities = useQuery({ queryKey: ["legal-entities"], queryFn: () => listLegalEntities(token) });

  const requestComplete =
    !!request.property_id &&
    request.description.trim() !== "" &&
    Number(request.quantity) > 0 &&
    Number(request.estimated_unit_cost) >= 0;
  const orderComplete = !!order.supplier_id && !!order.legal_entity_id;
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
      <PageHeader
        title={t("procurement.title")}
        subtitle={t("procurement.subtitle")}
        actions={<Button variant="secondary" onClick={() => scrollToSection("new-request")}>New request</Button>}
      />
      {error && <InlineError error={error} />}
      {(properties.error || items.error || uoms.error || suppliers.error || legalEntities.error) && (
        <div className="grid gap-2">
          {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
          {items.error && <InlineError error={items.error} onRetry={() => void items.refetch()} />}
          {uoms.error && <InlineError error={uoms.error} onRetry={() => void uoms.refetch()} />}
          {suppliers.error && <InlineError error={suppliers.error} onRetry={() => void suppliers.refetch()} />}
          {legalEntities.error && <InlineError error={legalEntities.error} onRetry={() => void legalEntities.refetch()} />}
        </div>
      )}

      <Section title={t("procurement.requests")}>
        <StatusLegend statuses={["draft","submitted","approved","rejected"]} className="mb-3" />
        <div id="purchase-requests">
          {requests.error ? (
            <ErrorState message={errorMessage(requests.error)} onRetry={() => void requests.refetch()} />
          ) : (
          <DataTable
            storageKey="procurement-requests"
            caption={t("procurement.requests")}
            columns={[
              {
                key: "request_number",
                header: t("common.number"),
                sortable: true,
                render: (row) => <CopyText value={row.request_number} />,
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
          )}
        </div>
      </Section>

      <Section title={t("procurement.orders")}>
        <StatusLegend statuses={["draft","issued","received","cancelled"]} className="mb-3" />
        {orders.error ? (
          <ErrorState message={errorMessage(orders.error)} onRetry={() => void orders.refetch()} />
        ) : (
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
        )}
      </Section>

      <Section title={t("procurement.newRequest")}>
        <div id="new-request" className="grid max-w-2xl gap-3">
          <EntitySelect
            label={t("common.property")}
            options={(properties.data ?? []).map((p) => ({ value: p.id, label: p.name, description: p.code }))}
            value={request.property_id}
            onChange={(property_id) => setRequest({ ...request, property_id })}
            disabled={properties.isLoading}
            emptyMessage={properties.isLoading ? t("common.loading") : "No properties found."}
            emptyAction={
              properties.error ? undefined : (
                <a href="#properties?tab=properties" className="font-medium text-brand-strong underline">Create a property</a>
              )
            }
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <Field label={t("procurement.lineDescription")}>
                <Input
                  placeholder={t("procurement.lineDescription")}
                  value={request.description}
                  onChange={(e) => setRequest({ ...request, description: e.target.value })}
                />
              </Field>
            </div>
            <Field label={t("common.quantity")}>
              <Input
                inputMode="decimal"
                placeholder={t("common.quantity")}
                value={request.quantity}
                onChange={(e) => setRequest({ ...request, quantity: e.target.value })}
              />
            </Field>
            <Field label={t("procurement.estimatedUnitCost")}>
              <Input
                inputMode="decimal"
                placeholder={t("procurement.estimatedUnitCost")}
                value={request.estimated_unit_cost}
                onChange={(e) => setRequest({ ...request, estimated_unit_cost: e.target.value })}
              />
            </Field>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <EntitySelect
              label={t("procurement.inventoryItem")}
              options={(items.data ?? [])
                .filter((i) => i.status !== "inactive")
                .map((i) => ({ value: i.id, label: i.name, description: i.code }))}
              value={request.inventory_item_id}
              onChange={(inventory_item_id) => {
                const item = (items.data ?? []).find((i) => i.id === inventory_item_id);
                setRequest({
                  ...request,
                  inventory_item_id,
                  uom_id: item?.base_uom_id ?? request.uom_id,
                });
              }}
              disabled={items.isLoading}
              emptyMessage={items.isLoading ? t("common.loading") : "No inventory items found."}
              emptyAction={
                items.error ? undefined : (
                  <a href="#inventory" className="font-medium text-brand-strong underline">Create inventory item</a>
                )
              }
            />
            <EntitySelect
              label={t("procurement.uom")}
              options={(uoms.data ?? []).map((u) => ({ value: u.id, label: u.name, description: u.code }))}
              value={request.uom_id}
              onChange={(uom_id) => setRequest({ ...request, uom_id })}
              disabled={uoms.isLoading}
              emptyMessage={uoms.isLoading ? t("common.loading") : "No units of measure found."}
            />
          </div>
          <InlineError error={create.error} />
          <Button className="w-40" disabled={create.isPending || !requestComplete} onClick={() => create.mutate()}>
            {t("procurement.createRequest")}
          </Button>
        </div>
      </Section>

      {selected && (
        <Section
          title={
            <span className="flex flex-wrap items-center gap-2">
              {t("common.selected")}
              <CopyText value={selected.request_number} />
              <StatusBadge status={selected.status} />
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
            <EntitySelect
              label={t("procurement.supplier")}
              options={(suppliers.data ?? [])
                .filter((s) => s.status !== "inactive")
                .map((s) => ({ value: s.id, label: s.name || s.code || "", description: s.code }))}
              value={order.supplier_id}
              onChange={(supplier_id) => setOrder({ ...order, supplier_id })}
              disabled={suppliers.isLoading}
              emptyMessage={suppliers.isLoading ? t("common.loading") : "No suppliers found."}
            />
            <EntitySelect
              label={t("procurement.legalEntity")}
              options={(legalEntities.data ?? []).map((e) => ({
                value: e.id,
                label: e.legal_name || e.name || e.code || "",
                description: e.code,
              }))}
              value={order.legal_entity_id}
              onChange={(legal_entity_id) => setOrder({ ...order, legal_entity_id })}
              disabled={legalEntities.isLoading}
              emptyMessage={legalEntities.isLoading ? t("common.loading") : "No legal entities found."}
              emptyAction={
                legalEntities.error ? undefined : (
                  <a href="#properties?tab=legal-entities" className="font-medium text-brand-strong underline">Set up legal entity</a>
                )
              }
            />
            <InlineError error={toOrder.error} />
            <Button className="w-52" onClick={() => toOrder.mutate()} disabled={toOrder.isPending || !orderComplete}>
              {t("procurement.createOrder")}
            </Button>
          </div>
        </Section>
      )}
    </div>
  );
}
