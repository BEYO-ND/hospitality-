const API_ORIGIN = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, "") ?? "";
const BASE = `${API_ORIGIN}/api/v1`;

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  tenant_id: string;
  membership_id: string;
}

export interface Reservation {
  id: string;
  code: string;
  status_code: string;
  property_id?: string;
  property_code?: string;
  property_name?: string;
  guest_profile_id?: string;
  guest_name?: string;
  guest_email?: string | null;
  guest_phone?: string | null;
  accommodation_unit_name?: string;
  check_in_date: string;
  check_out_date: string;
  accommodation_unit_id: string | null;
  total_amount: string;
  version?: number;
  adults?: number;
  children?: number;
  source?: string;
}

export interface FolioLineDetail {
  id: string;
  line_type: string;
  description: string;
  quantity: string;
  unit_amount: string;
  amount: string;
  status: string;
  reversal_of_line_id: string | null;
  created_at: string;
}

export interface FolioPaymentDetail {
  id: string;
  method: string;
  amount: string;
  status: string;
  paid_at: string;
  reference: string | null;
  deposit_id: string | null;
}

export interface FolioDepositDetail {
  id: string;
  amount: string;
  method: string;
  status: string;
  received_at: string;
  reference: string | null;
  deposit_policy_code: string;
  applied_at: string | null;
}

export interface FolioRefundDetail {
  id: string;
  amount: string;
  reason: string;
  status: string;
  payment_id: string | null;
  deposit_id: string | null;
  created_at: string;
  finance_reference: string | null;
  processed_at: string | null;
}

export interface FolioSummaryRow {
  id: string;
  code: string;
  status: string;
  guest_profile_id: string;
  guest_name: string;
  reservation_id: string | null;
  reservation_code: string | null;
  property_id: string;
  property_code: string;
  property_name: string;
  balance: string;
  opened_at: string;
}

export interface FolioDetail {
  folio: { id: string; code: string; status: string; opened_at: string };
  guest_profile_id: string;
  guest_name: string;
  reservation_code: string | null;
  property_code: string;
  property_name: string;
  balance: string;
  lines: FolioLineDetail[];
  payments: FolioPaymentDetail[];
  deposits: FolioDepositDetail[];
  refunds: FolioRefundDetail[];
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly detail: string,
    public readonly requestId?: string,
    /** Validation errors keyed by field name, when the API returns them. */
    public readonly fieldErrors?: Record<string, string>,
  ) {
    super(`${status}: ${detail}`);
    this.name = "ApiError";
  }
}

/** Request id of an API error, for support tickets. */
export function requestIdOf(error: unknown): string | undefined {
  return error instanceof ApiError ? error.requestId : undefined;
}

let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(handler: (() => void) | null) {
  unauthorizedHandler = handler;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init.headers ?? {}) },
  });
  if (!response.ok) {
    if (response.status === 401) {
      unauthorizedHandler?.();
    }
    const raw = await response.text();
    let detail = raw;
    let fieldErrors: Record<string, string> | undefined;
    try {
      const parsed = JSON.parse(raw) as { detail?: unknown; message?: unknown; errors?: unknown };
      const validation = Array.isArray(parsed.errors)
        ? parsed.errors
        : Array.isArray(parsed.detail)
          ? parsed.detail
          : null;
      if (validation) {
        fieldErrors = {};
        for (const item of validation as Array<{ loc?: unknown[]; msg?: string }>) {
          const field = [...(item.loc ?? [])].reverse().find((part) => typeof part === "string" && part !== "body") as
            | string
            | undefined;
          if (field && item.msg) {
            fieldErrors[field] = item.msg;
          }
        }
        detail =
          Object.entries(fieldErrors)
            .map(([field, message]) => `${field}: ${message}`)
            .join("; ") || (typeof parsed.message === "string" ? parsed.message : raw);
      } else if (parsed && typeof parsed.message === "string") {
        detail = parsed.message;
      } else if (parsed && typeof parsed.detail === "string") {
        detail = parsed.detail;
      }
    } catch {
      // Body is not JSON: keep the raw text.
    }
    const requestId = response.headers.get("x-request-id") ?? response.headers.get("request-id") ?? undefined;
    throw new ApiError(response.status, detail, requestId, fieldErrors);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

function auth(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

export function login(email: string, password: string, tenantCode: string): Promise<LoginResponse> {
  return request<LoginResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password, tenant_code: tenantCode }),
  });
}

export function refreshSession(refreshToken: string, tenantCode: string): Promise<LoginResponse> {
  return request<LoginResponse>("/auth/refresh", {
    method: "POST",
    body: JSON.stringify({ refresh_token: refreshToken, tenant_code: tenantCode }),
  });
}

export function getPermissions(token: string): Promise<string[]> {
  return request<string[]>("/me/permissions", { headers: auth(token) });
}

export function listReservations(token: string): Promise<Reservation[]> {
  return request<Reservation[]>("/reservations", { headers: auth(token) });
}

export interface ReservationCreate {
  property_id: string;
  guest_profile_id: string;
  accommodation_category_id: string;
  accommodation_unit_id?: string;
  status_code: string;
  check_in_date: string;
  check_out_date: string;
  base_amount: string;
}

export function createReservation(token: string, body: ReservationCreate): Promise<Reservation> {
  return request<Reservation>("/reservations", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function listFolios(token: string): Promise<FolioSummaryRow[]> {
  return request<FolioSummaryRow[]>("/folios", { headers: auth(token) });
}

export function getFolio(token: string, folioId: string): Promise<FolioDetail> {
  return request<FolioDetail>(`/folios/${folioId}`, { headers: auth(token) });
}

export function postFolioPayment(
  token: string,
  folioId: string,
  body: { method: string; amount: string; idempotency_key: string },
): Promise<{ payment_id: string; balance: string }> {
  return request<{ payment_id: string; balance: string }>(`/folios/${folioId}/payments`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function recordFolioDeposit(
  token: string,
  folioId: string,
  body: { amount: string; method: string; reference?: string },
): Promise<{
  id: string;
  amount: string;
  method: string;
  status: string;
  deposit_policy_code: string;
  received_at: string;
}> {
  return request(`/folios/${folioId}/deposits`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function requestFolioRefund(
  token: string,
  folioId: string,
  body: { payment_id?: string; deposit_id?: string; amount: string; reason: string },
): Promise<{ id: string; status: string; amount: string; approval_id: string }> {
  return request(`/folios/${folioId}/refunds`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function approveRefund(
  token: string,
  refundId: string,
  approve: boolean,
): Promise<{ id: string; status: string }> {
  return request(`/refunds/${refundId}/approve`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ approve }),
  });
}

export function processRefund(
  token: string,
  refundId: string,
  financeReference: string,
): Promise<{ id: string; status: string; processed_at: string | null }> {
  return request(`/refunds/${refundId}/process`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ finance_reference: financeReference }),
  });
}

export function applyDeposit(
  token: string,
  depositId: string,
): Promise<{ id: string; status: string; applied_at: string | null }> {
  return request(`/deposits/${depositId}/apply`, { method: "POST", headers: auth(token) });
}

export function voidFolioLine(
  token: string,
  folioId: string,
  lineId: string,
): Promise<{ id: string; line_type: string; amount: string }> {
  return request(`/folios/${folioId}/lines/${lineId}/void`, { method: "POST", headers: auth(token) });
}

export interface OccupancyRow {
  property_id: string;
  property_code?: string;
  property_name?: string;
  stay_date: string;
  rooms_occupied: number;
}

export interface RevenueRow {
  property_id: string;
  property_code?: string;
  property_name?: string;
  business_date: string;
  line_type: string;
  amount: string;
}

export interface StockRow {
  item_id: string;
  item_code?: string;
  item_name?: string;
  warehouse_id: string;
  warehouse_code?: string;
  warehouse_name?: string;
  quantity: string;
  value_amount: string;
}

function reports<T>(token: string, path: string): Promise<T> {
  return request<T>(`/reports/${path}`, { headers: auth(token) });
}

export function getOccupancyReport(token: string, startDate: string, endDate: string): Promise<OccupancyRow[]> {
  return reports<OccupancyRow[]>(token, `occupancy?start_date=${startDate}&end_date=${endDate}`);
}

export function getRevenueReport(token: string, startDate: string, endDate: string): Promise<RevenueRow[]> {
  return reports<RevenueRow[]>(token, `revenue?start_date=${startDate}&end_date=${endDate}`);
}

export function getStockReport(token: string): Promise<StockRow[]> {
  return reports<StockRow[]>(token, "stock");
}

export interface Order {
  id: string;
  order_number: string;
  status_code: string;
  total_amount: string;
}

export interface OutletRow {
  id: string;
  property_id: string;
  code: string;
  name: string;
}

export interface MenuItemRow {
  id: string;
  property_id: string;
  outlet_id: string;
  code: string;
  name: string;
}

export function listOutlets(token: string): Promise<OutletRow[]> {
  return request<OutletRow[]>("/outlets", { headers: auth(token) });
}

export function listMenuItems(token: string): Promise<MenuItemRow[]> {
  return request<MenuItemRow[]>("/menu-items", { headers: auth(token) });
}

export interface MenuItemCreate {
  property_id: string;
  outlet_id: string;
  code: string;
  name: string;
  item_type?: string;
  description?: string;
  is_stock_tracked?: boolean;
  inventory_item_id?: string;
  tax_code_id?: string;
  price?: string;
}

export function createMenuItem(token: string, body: MenuItemCreate): Promise<{ id: string; code: string }> {
  return request<{ id: string; code: string }>("/menu-items", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function listOrders(token: string): Promise<Order[]> {
  return request<Order[]>("/orders", { headers: auth(token) });
}

export function createOrder(
  token: string,
  body: { property_id: string; outlet_id: string; order_type: string; customer_type: string },
): Promise<Order> {
  return request<Order>("/orders", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function addOrderLine(
  token: string,
  orderId: string,
  body: { menu_item_id: string; quantity: string; idempotency_key: string },
): Promise<{ id: string; line_no: number; unit_price: string; tax_amount: string }> {
  return request(`/orders/${orderId}/lines`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function submitOrder(token: string, orderId: string): Promise<{ kitchen_ticket_id: string }> {
  return request(`/orders/${orderId}/submit`, { method: "POST", headers: auth(token) });
}

export function completeOrder(token: string, orderId: string): Promise<Order> {
  return request<Order>(`/orders/${orderId}/complete`, { method: "POST", headers: auth(token) });
}

export function cancelOrder(token: string, orderId: string): Promise<Order> {
  return request<Order>(`/orders/${orderId}/cancel`, { method: "POST", headers: auth(token) });
}

export interface StockBalance {
  item_id: string;
  warehouse_id: string;
  item_code: string;
  item_name: string;
  warehouse_code: string;
  warehouse_name: string;
  quantity: string;
  average_cost: string;
}

export interface StockMovement {
  id: string;
  movement_type: string;
  quantity: string;
  unit_cost: string;
  item_id: string;
  item_code: string;
  item_name: string;
  warehouse_name: string;
  posted_at: string;
}

export interface InventoryItemRow {
  id: string;
  code: string;
  name: string;
  status: string;
  property_id: string | null;
  base_uom_id: string;
}

export interface InventoryWarehouseRow {
  id: string;
  code: string;
  name: string;
  warehouse_type: string;
}

export interface UomRow {
  id: string;
  code: string;
  name: string;
  dimension: string;
}

export function listStockBalances(token: string): Promise<StockBalance[]> {
  return request<StockBalance[]>("/stock-balances", { headers: auth(token) });
}

export function listStockMovements(token: string): Promise<StockMovement[]> {
  return request<StockMovement[]>("/stock-movements", { headers: auth(token) });
}

export function listInventoryItems(token: string): Promise<InventoryItemRow[]> {
  return request<InventoryItemRow[]>("/items", { headers: auth(token) });
}

export interface InventoryCategoryRow {
  id: string;
  code: string;
  name: string;
  status: string;
}

export function listInventoryCategories(token: string): Promise<InventoryCategoryRow[]> {
  return request<InventoryCategoryRow[]>("/categories", { headers: auth(token) });
}

export interface ItemCreate {
  category_id: string;
  base_uom_id: string;
  code: string;
  name: string;
  property_id?: string;
  is_batch_tracked?: boolean;
  is_expiry_tracked?: boolean;
}

export function createInventoryItem(token: string, body: ItemCreate): Promise<{ id: string; code: string }> {
  return request<{ id: string; code: string }>("/items", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function listWarehouses(token: string): Promise<InventoryWarehouseRow[]> {
  return request<InventoryWarehouseRow[]>("/warehouses", { headers: auth(token) });
}

export function listUoms(token: string): Promise<UomRow[]> {
  return request<UomRow[]>("/uoms", { headers: auth(token) });
}

export interface MovementCreate {
  property_id: string;
  item_id: string;
  warehouse_id: string;
  uom_id: string;
  movement_type: string;
  quantity: string;
  source_module: string;
  idempotency_key: string;
  unit_cost?: string;
}

export function postStockMovement(
  token: string,
  body: MovementCreate,
): Promise<{ id: string; quantity: string; unit_cost: string }> {
  return request("/stock-movements", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export interface PurchaseRequest {
  id: string;
  request_number: string;
  status: string;
}

export interface PurchaseOrder {
  id: string;
  order_number: string;
  status: string;
}

export function listPurchaseRequests(token: string): Promise<PurchaseRequest[]> {
  return request<PurchaseRequest[]>("/purchase-requests", { headers: auth(token) });
}

export function listPurchaseOrders(token: string): Promise<PurchaseOrder[]> {
  return request<PurchaseOrder[]>("/purchase-orders", { headers: auth(token) });
}

export function createPurchaseRequest(
  token: string,
  body: {
    property_id: string;
    lines: {
      description: string;
      quantity: string;
      estimated_unit_cost: string;
      inventory_item_id?: string;
      uom_id?: string;
    }[];
  },
): Promise<PurchaseRequest> {
  return request<PurchaseRequest>("/purchase-requests", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function submitPurchaseRequest(token: string, id: string): Promise<PurchaseRequest> {
  return request<PurchaseRequest>(`/purchase-requests/${id}/submit`, { method: "POST", headers: auth(token) });
}

export function approvePurchaseRequest(
  token: string,
  id: string,
  decision: "approved" | "rejected",
): Promise<PurchaseRequest> {
  return request<PurchaseRequest>(`/purchase-requests/${id}/approve`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ decision }),
  });
}

export function orderFromRequest(
  token: string,
  id: string,
  body: { supplier_id: string; legal_entity_id: string },
): Promise<PurchaseOrder> {
  return request<PurchaseOrder>(`/purchase-requests/${id}/orders`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function issuePurchaseOrder(token: string, id: string): Promise<PurchaseOrder> {
  return request<PurchaseOrder>(`/purchase-orders/${id}/issue`, { method: "POST", headers: auth(token) });
}

export interface PayrollRun {
  id: string;
  run_number: string;
  status: string;
  total_net: string;
}

export function listPayrollRuns(token: string): Promise<PayrollRun[]> {
  return request<PayrollRun[]>("/payroll-runs", { headers: auth(token) });
}

export function createPayrollRun(
  token: string,
  body: {
    legal_entity_id: string;
    accounting_book_id: string;
    financial_period_id: string;
    period_start: string;
    period_end: string;
  },
): Promise<PayrollRun> {
  return request<PayrollRun>("/payroll-runs", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function calculatePayrollRun(
  token: string,
  id: string,
): Promise<PayrollRun & { total_gross: string; total_deductions: string }> {
  return request(`/payroll-runs/${id}/calculate`, { method: "POST", headers: auth(token) });
}

export function approvePayrollRun(token: string, id: string): Promise<PayrollRun> {
  return request<PayrollRun>(`/payroll-runs/${id}/approve`, { method: "POST", headers: auth(token) });
}

export function postPayrollRun(token: string, id: string, journalEntryId: string): Promise<PayrollRun> {
  return request<PayrollRun>(`/payroll-runs/${id}/post`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ journal_entry_id: journalEntryId }),
  });
}

export interface Subscription {
  id: string;
  status: string;
  base_amount: string;
  billing_interval: string;
  plan_id?: string;
  plan_name?: string;
  plan_code?: string;
  currency_code?: string;
  start_date?: string;
  end_date?: string | null;
}

export interface BillingPlanRow {
  id: string;
  code: string;
  name: string;
  description: string;
  billing_interval: string;
}

export interface BillingModuleRow {
  id: string;
  code: string;
  name: string;
  description: string;
  is_core: boolean;
}

export interface BillingPeriod {
  id: string;
  year: number;
  month: number;
  status: string;
}

export function listSubscriptions(token: string): Promise<Subscription[]> {
  return request<Subscription[]>("/subscriptions", { headers: auth(token) });
}

export function listBillingPlans(token: string): Promise<BillingPlanRow[]> {
  return request<BillingPlanRow[]>("/billing/plans", { headers: auth(token) });
}

export function listBillingModules(token: string): Promise<BillingModuleRow[]> {
  return request<BillingModuleRow[]>("/billing/modules", { headers: auth(token) });
}

export function createSubscription(
  token: string,
  body: { plan_id: string; billing_interval: string; base_amount: string; currency_code: string; start_date: string },
): Promise<Subscription> {
  return request<Subscription>("/subscriptions", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function applySubscriptionChange(
  token: string,
  id: string,
  body: { change_type: string; to_value: Record<string, unknown> },
): Promise<{ id: string; change_type: string }> {
  return request(`/subscriptions/${id}/changes`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listBillingPeriods(token: string): Promise<BillingPeriod[]> {
  return request<BillingPeriod[]>("/billing-periods", { headers: auth(token) });
}

export function createBillingPeriod(token: string, year: number, month: number): Promise<BillingPeriod> {
  return request<BillingPeriod>("/billing-periods", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ year, month }),
  });
}

export function lockBillingPeriod(token: string, id: string): Promise<BillingPeriod> {
  return request<BillingPeriod>(`/billing-periods/${id}/lock`, { method: "POST", headers: auth(token) });
}

export function closeBillingPeriod(token: string, id: string): Promise<BillingPeriod> {
  return request<BillingPeriod>(`/billing-periods/${id}/close`, { method: "POST", headers: auth(token) });
}

export function issueSaasInvoice(
  token: string,
  periodId: string,
  subscriptionId: string,
  taxRate: string,
): Promise<{ id: string; invoice_number: string; total: string; status: string }> {
  return request(`/billing-periods/${periodId}/invoice`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ subscription_id: subscriptionId, tax_rate: taxRate }),
  });
}

export interface HousekeepingTask {
  id: string;
  task_number: string;
  status: string;
  accommodation_unit_id: string;
  assigned_to_employee_id: string | null;
}

export function listHousekeepingTasks(token: string): Promise<HousekeepingTask[]> {
  return request<HousekeepingTask[]>("/housekeeping-tasks", { headers: auth(token) });
}

export function getRoomStatus(
  token: string,
  unitId: string,
): Promise<{ accommodation_unit_id: string; status_code: string }> {
  return request(`/room-status/${unitId}`, { headers: auth(token) });
}

export interface HousekeepingTaskTypeRow {
  id: string;
  code: string;
  name: string;
  status: string;
}

export interface EmployeeRow {
  id: string;
  employee_number: string;
  display_name: string;
  status: string;
  property_id: string | null;
}

export function listHousekeepingTaskTypes(token: string): Promise<HousekeepingTaskTypeRow[]> {
  return request<HousekeepingTaskTypeRow[]>("/housekeeping/task-types", { headers: auth(token) });
}

export function listEmployees(token: string): Promise<EmployeeRow[]> {
  return request<EmployeeRow[]>("/employees", { headers: auth(token) });
}

export function createHousekeepingTask(
  token: string,
  body: { property_id: string; accommodation_unit_id: string; task_type_id: string },
): Promise<{ id: string; task_number: string; status: string }> {
  return request("/housekeeping-tasks", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function assignHousekeepingTask(
  token: string,
  id: string,
  employeeId: string,
): Promise<{ id: string; status: string }> {
  return request(`/housekeeping-tasks/${id}/assign`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ employee_id: employeeId }),
  });
}

export function completeHousekeepingTask(
  token: string,
  id: string,
  inspectionRequired: boolean,
): Promise<{ id: string; status: string }> {
  return request(`/housekeeping-tasks/${id}/complete`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ inspection_required: inspectionRequired }),
  });
}

export interface MaintenanceRequestRow {
  id: string;
  request_number: string;
  title: string;
  status: string;
  priority: string;
}

export interface WorkOrderRow {
  id: string;
  work_order_number: string;
  status: string;
  total_cost: string;
}

export function listMaintenanceRequests(token: string): Promise<MaintenanceRequestRow[]> {
  return request<MaintenanceRequestRow[]>("/maintenance-requests", { headers: auth(token) });
}

export function createMaintenanceRequest(
  token: string,
  body: { property_id: string; title: string; description?: string; accommodation_unit_id?: string; priority: string },
): Promise<{ id: string; request_number: string; status: string }> {
  return request("/maintenance-requests", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listWorkOrders(token: string): Promise<WorkOrderRow[]> {
  return request<WorkOrderRow[]>("/work-orders", { headers: auth(token) });
}

export function createWorkOrder(
  token: string,
  body: { property_id: string; work_order_type: string; maintenance_request_id?: string; accommodation_unit_id?: string; priority: string },
): Promise<{ id: string; work_order_number: string; status: string }> {
  return request("/work-orders", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function addWorkOrderLine(
  token: string,
  workOrderId: string,
  body: { description: string; labor_hours?: string; labor_rate?: string; quantity?: string; unit_cost?: string },
): Promise<{ id: string; line_no: number; line_cost: string }> {
  return request(`/work-orders/${workOrderId}/lines`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function completeWorkOrder(token: string, workOrderId: string): Promise<{ id: string; status: string; total_cost: string }> {
  return request(`/work-orders/${workOrderId}/complete`, { method: "POST", headers: auth(token), body: JSON.stringify({}) });
}

export function recordRoomInspection(
  token: string,
  body: { task_id: string; result: string; items: { item_name: string; result: string }[] },
): Promise<{ id: string; inspection_number: string; result: string }> {
  return request("/room-inspections", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export interface PlatformTenant {
  id: string;
  code: string;
  name: string;
  status: string;
  region_code: string;
}

export interface PlatformAdminRow {
  id: string;
  user_id: string;
  status: string;
}

export interface PlatformUserRow {
  id: string;
  email: string;
  display_name: string;
  status: string;
}

export function listPlatformTenants(token: string): Promise<PlatformTenant[]> {
  return request<PlatformTenant[]>("/platform/tenants", { headers: auth(token) });
}

export function createPlatformTenant(
  token: string,
  body: { code: string; name: string; region_code: string; currency_code: string; timezone: string },
): Promise<PlatformTenant> {
  return request<PlatformTenant>("/platform/tenants", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function updatePlatformTenant(
  token: string,
  id: string,
  body: { name?: string; status?: string },
): Promise<PlatformTenant> {
  return request<PlatformTenant>(`/platform/tenants/${id}`, {
    method: "PATCH",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function listPlatformAdmins(token: string): Promise<PlatformAdminRow[]> {
  return request<PlatformAdminRow[]>("/platform/admins", { headers: auth(token) });
}

export function listPlatformUsers(token: string): Promise<PlatformUserRow[]> {
  return request<PlatformUserRow[]>("/platform/users", { headers: auth(token) });
}

export function grantPlatformAdmin(token: string, userId: string): Promise<PlatformAdminRow> {
  return request<PlatformAdminRow>("/platform/admins", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ user_id: userId }),
  });
}

export function setPlatformAdminStatus(token: string, userId: string, status: string): Promise<PlatformAdminRow> {
  return request<PlatformAdminRow>(`/platform/admins/${userId}`, {
    method: "PATCH",
    headers: auth(token),
    body: JSON.stringify({ status }),
  });
}

export interface LookupRow {
  id: string;
  code?: string;
  name?: string;
  legal_name?: string;
  account_type?: string;
  accounting_book_id?: string;
  year?: number;
  month?: number;
  start_date?: string;
  end_date?: string;
  status?: string;
}

export interface ApInvoiceLookupRow {
  id: string;
  invoice_number: string;
  total: string;
  status: string;
}

export function createAccountingBook(token: string, body: { legal_entity_id: string; code: string; name: string }): Promise<{ id: string; code: string; name: string; status: string }> {
  return request("/accounting-books", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listAccountingBooks(token: string): Promise<LookupRow[]> {
  return request<LookupRow[]>("/accounting-books", { headers: auth(token) });
}

export function listAccounts(token: string): Promise<LookupRow[]> {
  return request<LookupRow[]>("/accounts", { headers: auth(token) });
}

export function listFinancialPeriods(token: string): Promise<LookupRow[]> {
  return request<LookupRow[]>("/financial-periods", { headers: auth(token) });
}

export function listLegalEntities(token: string): Promise<LookupRow[]> {
  return request<LookupRow[]>("/legal-entities", { headers: auth(token) });
}

export function listSuppliers(token: string): Promise<LookupRow[]> {
  return request<LookupRow[]>("/suppliers", { headers: auth(token) });
}

export interface JournalEntry {
  id: string;
  journal_number: string;
  posting_date: string;
  status: string;
  source_module: string;
}

export interface ApInvoice {
  id: string;
  invoice_number: string;
  total: string;
  balance: string;
  status: string;
}

export interface FinancePayment {
  id: string;
  payment_type: string;
  direction: string;
  amount: string;
  status: string;
}

export function listJournalEntries(token: string): Promise<JournalEntry[]> {
  return request<JournalEntry[]>("/journal-entries", { headers: auth(token) });
}

export function createJournalEntry(
  token: string,
  body: {
    accounting_book_id: string;
    financial_period_id: string;
    posting_date: string;
    source_module: string;
    idempotency_key: string;
    lines: { account_id: string; debit_amount?: string; credit_amount?: string }[];
  },
): Promise<JournalEntry> {
  return request<JournalEntry>("/journal-entries", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function postJournalEntry(token: string, id: string): Promise<JournalEntry> {
  return request<JournalEntry>(`/journal-entries/${id}/post`, { method: "POST", headers: auth(token) });
}

export function listApInvoices(token: string): Promise<ApInvoice[]> {
  return request<ApInvoice[]>("/ap-invoices", { headers: auth(token) });
}

export function createApInvoice(
  token: string,
  body: {
    property_id: string;
    legal_entity_id: string;
    accounting_book_id: string;
    supplier_id: string;
    invoice_number: string;
    invoice_date: string;
    total_amount: string;
  },
): Promise<{ id: string; balance: string; status: string }> {
  return request("/ap-invoices", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listFinancePayments(token: string): Promise<FinancePayment[]> {
  return request<FinancePayment[]>("/payments", { headers: auth(token) });
}

export function recordFinancePayment(
  token: string,
  body: {
    legal_entity_id: string;
    payment_type: string;
    amount: string;
    paid_at: string;
    source_module: string;
    idempotency_key: string;
    allocations: { kind: string; invoice_id: string; amount: string }[];
  },
): Promise<{ id: string; amount: string; status: string }> {
  return request("/payments", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export interface LaundryJob {
  id: string;
  job_number: string;
  status: string;
  service_mode: string;
  total_cost: string;
}

export interface LinenTypeRow {
  id: string;
  code: string;
  name: string;
  status: string;
}

export interface LaundryProviderRow {
  id: string;
  code: string;
  name: string;
  status: string;
}

export interface LinenConditionRow {
  code: string;
  name: string;
  is_terminal: boolean;
  sort_order: number;
}

export function listLinenTypes(token: string): Promise<LinenTypeRow[]> {
  return request<LinenTypeRow[]>("/laundry/linen-types", { headers: auth(token) });
}

export interface LinenTypeCreate {
  inventory_item_id: string;
  code: string;
  name: string;
  size?: string;
}

export function createLinenType(
  token: string,
  body: LinenTypeCreate,
): Promise<{ id: string; code: string; name: string; status: string }> {
  return request<{ id: string; code: string; name: string; status: string }>("/laundry/linen-types", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function listLaundryProviders(token: string): Promise<LaundryProviderRow[]> {
  return request<LaundryProviderRow[]>("/laundry/providers", { headers: auth(token) });
}

export function listLinenConditions(token: string): Promise<LinenConditionRow[]> {
  return request<LinenConditionRow[]>("/laundry/linen-conditions", { headers: auth(token) });
}

export function listLaundryJobs(token: string): Promise<LaundryJob[]> {
  return request<LaundryJob[]>("/laundry-jobs", { headers: auth(token) });
}

export function createLaundryJob(
  token: string,
  body: { property_id: string; service_mode: string; job_type: string; provider_id?: string },
): Promise<{ id: string; job_number: string; status: string }> {
  return request("/laundry-jobs", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function addLaundryLine(
  token: string,
  jobId: string,
  body: { linen_type_id: string; condition_code: string; quantity: string; unit_cost: string },
): Promise<{ id: string; total_cost: string }> {
  return request(`/laundry-jobs/${jobId}/lines`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function laundryAction(
  token: string,
  jobId: string,
  action: "dispatch" | "receive" | "complete",
): Promise<LaundryJob> {
  return request<LaundryJob>(`/laundry-jobs/${jobId}/${action}`, { method: "POST", headers: auth(token) });
}

export interface GuestProfileRow {
  id: string;
  guest_type: string;
  name: string;
  first_name: string | null;
  last_name: string | null;
  company_name: string | null;
  email: string | null;
  phone: string | null;
  id_type: string | null;
  id_number: string | null;
  date_of_birth: string | null;
  address: Record<string, unknown> | null;
  preferences: Record<string, unknown> | null;
  status: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface GuestProfileInput {
  guest_type?: string;
  first_name?: string | null;
  last_name?: string | null;
  company_name?: string | null;
  email?: string | null;
  phone?: string | null;
  id_type?: string | null;
  id_number?: string | null;
  date_of_birth?: string | null;
  address?: Record<string, unknown> | null;
  preferences?: Record<string, unknown> | null;
  status?: string;
}

export interface GuestDuplicateMatch {
  id: string;
  name: string;
  guest_type: string;
  email: string | null;
  phone: string | null;
  id_type: string | null;
  id_number: string | null;
  status: string;
  match_reasons: string[];
}

export interface GuestReservationRow {
  id: string;
  code: string;
  status_code: string;
  property_id: string;
  property_code: string;
  property_name: string;
  check_in_date: string;
  check_out_date: string;
  total_amount: string;
  adults?: number;
  children?: number;
}

export interface GuestFolioRow {
  id: string;
  code: string;
  status: string;
  reservation_id: string | null;
  reservation_code: string | null;
  property_id: string;
  property_code: string;
  property_name: string;
  balance: string;
  opened_at: string;
  closed_at: string | null;
}

export interface GuestRefundRow {
  id: string;
  folio_id: string;
  folio_code: string;
  amount: string;
  reason: string;
  status: string;
  created_at: string;
  processed_at: string | null;
  finance_reference: string | null;
}

export interface GuestDepositRow {
  id: string;
  folio_id: string | null;
  folio_code: string | null;
  amount: string;
  method: string;
  status: string;
  received_at: string;
  reference: string | null;
  deposit_policy_code: string;
}

export interface GuestProfile360 {
  profile: GuestProfileRow;
  can_view_reservations: boolean;
  can_view_folios: boolean;
  summary: {
    reservations_count: number;
    completed_stays: number;
    upcoming_stays: number;
    open_folios: number;
    outstanding_balance: string;
    processed_refunds_total: string;
  };
  reservations: GuestReservationRow[];
  folios: GuestFolioRow[];
  refunds: GuestRefundRow[];
  deposits: GuestDepositRow[];
}

export interface PropertyRow {
  id: string;
  code: string;
  name: string;
  property_type: string;
  status: string;
}

export function listGuestProfiles(
  token: string,
  params: { q?: string; status?: string; limit?: number; offset?: number } = {},
): Promise<GuestProfileRow[]> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") {
      query.set(key, String(value));
    }
  }
  const qs = query.toString();
  return request<GuestProfileRow[]>(`/guest-profiles${qs ? `?${qs}` : ""}`, { headers: auth(token) });
}

export function findDuplicateGuests(
  token: string,
  params: { email?: string; phone?: string; id_number?: string; exclude_id?: string },
): Promise<GuestDuplicateMatch[]> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value && value.trim() !== "") {
      query.set(key, value.trim());
    }
  }
  const qs = query.toString();
  if (!qs) {
    return Promise.resolve([]);
  }
  return request<GuestDuplicateMatch[]>(`/guest-profiles/duplicates?${qs}`, { headers: auth(token) });
}

export function createGuestProfile(token: string, body: GuestProfileInput): Promise<GuestProfileRow> {
  return request<GuestProfileRow>("/guest-profiles", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function getGuestProfile(token: string, guestId: string): Promise<GuestProfile360> {
  return request<GuestProfile360>(`/guest-profiles/${guestId}`, { headers: auth(token) });
}

export function updateGuestProfile(token: string, guestId: string, body: GuestProfileInput): Promise<GuestProfileRow> {
  return request<GuestProfileRow>(`/guest-profiles/${guestId}`, {
    method: "PATCH",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function listProperties(token: string): Promise<PropertyRow[]> {
  return request<PropertyRow[]>("/properties", { headers: auth(token) });
}

export interface AccommodationCategoryRow {
  id: string;
  property_id: string;
  code: string;
  name: string;
  category_type: string;
}

export interface AccommodationUnitRow {
  id: string;
  property_id: string;
  accommodation_category_id: string;
  code: string;
  name: string | null;
  status: string;
}

export function createAccommodationCategory(token: string, body: { property_id: string; code: string; name: string; category_type: string }): Promise<{ id: string; code: string }> {
  return request("/accommodation-categories", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function createAccommodationUnit(token: string, body: { property_id: string; accommodation_category_id: string; code: string; name?: string }): Promise<{ id: string; code: string }> {
  return request("/accommodation-units", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listAccommodationCategories(token: string): Promise<AccommodationCategoryRow[]> {
  return request<AccommodationCategoryRow[]>("/accommodation-categories", { headers: auth(token) });
}

export function listAccommodationUnits(token: string, propertyId?: string): Promise<AccommodationUnitRow[]> {
  const qs = propertyId ? `?property_id=${propertyId}` : "";
  return request<AccommodationUnitRow[]>(`/accommodation-units${qs}`, { headers: auth(token) });
}

export function quoteRate(
  token: string,
  params: { property_id: string; accommodation_category_id: string; check_in: string; check_out: string },
): Promise<{ nightly_amount: string; nights: number; total: string }> {
  const query = new URLSearchParams(params).toString();
  return request(`/rates/quote?${query}`, { headers: auth(token) });
}

export interface RoleRow {
  id: string;
  code: string;
  name: string;
  status: string;
}

export interface MembershipRow {
  id: string;
  user_id: string;
  email: string | null;
  display_name: string | null;
  status: string;
  department_id: string | null;
  job_title: string | null;
  role_codes: string[];
}

export function listRoles(token: string): Promise<RoleRow[]> {
  return request<RoleRow[]>("/roles", { headers: auth(token) });
}

export function createRole(
  token: string,
  body: { code: string; name: string; description?: string },
): Promise<RoleRow> {
  return request<RoleRow>("/roles", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listMemberships(token: string): Promise<MembershipRow[]> {
  return request<MembershipRow[]>("/memberships", { headers: auth(token) });
}

export function setMembershipRoles(
  token: string,
  membershipId: string,
  roleIds: string[],
): Promise<{ role_id: string; status: string }[]> {
  return request(`/memberships/${membershipId}/roles`, {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify({ role_ids: roleIds }),
  });
}

export function setMembershipStatus(
  token: string,
  membershipId: string,
  status: "active" | "suspended" | "removed",
): Promise<{ id: string; status: string; revoked_sessions: number }> {
  return request(`/memberships/${membershipId}/status`, {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify({ status }),
  });
}

export function inviteMember(
  token: string,
  body: { email: string; initial_role_id?: string },
): Promise<{ invitation_id: string; token: string; expires_at: string }> {
  return request("/memberships/invitations", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function getReservation(token: string, id: string): Promise<Reservation> {
  return request<Reservation>(`/reservations/${id}`, { headers: auth(token) });
}

export type ReservationActionName = "confirm" | "check-in" | "check-out" | "cancel" | "no-show";

export function updateReservation(
  token: string,
  id: string,
  body: { accommodation_unit_id?: string | null; check_in_date?: string; check_out_date?: string; adults?: number; children?: number; version?: number },
): Promise<Reservation> {
  return request<Reservation>(`/reservations/${id}`, {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function reservationAction(
  token: string,
  id: string,
  action: ReservationActionName,
  reason?: string,
): Promise<Reservation> {
  return request<Reservation>(`/reservations/${id}/${action}`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ reason }),
  });
}

export interface ReservationHistoryRow {
  id: string;
  change_type: string;
  from_values: Record<string, unknown> | null;
  to_values: Record<string, unknown>;
  old_status_code: string | null;
  new_status_code: string | null;
  reason: string | null;
  changed_at: string;
  changed_by: string;
}

export function getReservationHistory(token: string, id: string): Promise<ReservationHistoryRow[]> {
  return request<ReservationHistoryRow[]>(`/reservations/${id}/history`, { headers: auth(token) });
}

/* ------------------------- Notifications (DB-15) ------------------------- */

export interface NotificationTemplateRow {
  id: string;
  code: string;
  name: string;
  channel: string;
  is_active: boolean;
}

export function listNotificationTemplates(token: string): Promise<NotificationTemplateRow[]> {
  return request<NotificationTemplateRow[]>("/notification-templates", { headers: auth(token) });
}

export function createNotificationTemplate(
  token: string,
  body: { code: string; name: string; channel: string; subject_template: string; body_template: string },
): Promise<{ id: string; code: string }> {
  return request("/notification-templates", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function sendNotification(
  token: string,
  body: { template_id: string; recipient_code: string },
): Promise<{ notification_id: string; delivery_id: string; channel: string }> {
  return request("/notifications", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export interface NotificationInboxRow {
  id: string;
  template_id: string;
  recipient_code: string;
  status: string;
  created_at: string;
  read_at: string | null;
}

export function listNotifications(token: string, limit = 50): Promise<NotificationInboxRow[]> {
  return request<NotificationInboxRow[]>(`/notifications?limit=${limit}`, { headers: auth(token) });
}

export function markNotificationRead(token: string, notificationId: string): Promise<{ id: string; read_at: string }> {
  return request(`/notifications/${notificationId}/read`, { method: "POST", headers: auth(token) });
}

export function deliverNotification(
  token: string,
  notificationId: string,
): Promise<{ id: string; status: string; attempts: number }> {
  return request(`/notifications/${notificationId}/deliver`, { method: "POST", headers: auth(token) });
}

export interface OutboxEventRow {
  event_id: string;
  event_type: string;
  status: string;
  attempts: number;
  occurred_at: string;
  dead_letter_reason: string | null;
}

export function listOutboxEvents(token: string, status?: string, limit = 100): Promise<OutboxEventRow[]> {
  const query = new URLSearchParams({ limit: String(limit) });
  if (status) {
    query.set("status", status);
  }
  return request<OutboxEventRow[]>(`/outbox-events?${query.toString()}`, { headers: auth(token) });
}

export function retryOutboxEvent(token: string, eventId: string): Promise<{ event_id: string; status: string }> {
  return request(`/outbox-events/${eventId}/retry`, { method: "POST", headers: auth(token) });
}

export function undoOutboxRetry(token: string, eventId: string): Promise<{ event_id: string; status: string }> {
  return request(`/outbox-events/${eventId}/retry/undo`, { method: "POST", headers: auth(token) });
}

export interface TenantAdminResult {
  user_id: string;
  email: string;
  membership_id: string;
  created_user: boolean;
  roles: string[];
}

export function createTenantAdmin(
  token: string,
  tenantId: string,
  body: { email: string; password: string; display_name?: string; role_ids?: string[] },
): Promise<TenantAdminResult> {
  return request(`/platform/tenants/${tenantId}/admins`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function updateRole(
  token: string,
  roleId: string,
  body: { name?: string; description?: string; status?: "active" | "inactive" },
): Promise<{ id: string; code: string; name: string; description: string | null; status: string }> {
  return request(`/roles/${roleId}`, {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export interface PosTerminalRow {
  id: string;
  code: string;
  name: string;
  status: string;
  open_shift_id: string | null;
}

export interface PosProductRow {
  id: string;
  code: string;
  name: string;
  item_type: string;
  price: string;
  inventory_item_id: string | null;
}

export interface PosSaleRow {
  id: string;
  sale_number: string;
  status: string;
  subtotal_amount: string;
  discount_amount: string;
  tax_amount: string;
  total_amount: string;
  held_at: string | null;
  completed_at: string | null;
  voided_at: string | null;
}

export interface PosShiftRow {
  id: string;
  terminal_id: string;
  status: string;
  opening_float: string;
  expected_cash: string;
  counted_cash: string | null;
  cash_variance: string | null;
  opened_at: string;
  closed_at: string | null;
}

export function listPosTerminals(token: string): Promise<PosTerminalRow[]> {
  return request<PosTerminalRow[]>("/pos/terminals", { headers: auth(token) });
}

export function createPosTerminal(
  token: string,
  body: { property_id: string; code: string; name: string },
): Promise<PosTerminalRow> {
  return request("/pos/terminals", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listPosProducts(token: string): Promise<PosProductRow[]> {
  return request<PosProductRow[]>("/pos/products", { headers: auth(token) });
}

export function openPosShift(token: string, terminalId: string, openingFloat: string): Promise<PosShiftRow> {
  return request(`/pos/terminals/${terminalId}/shifts`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ opening_float: openingFloat }),
  });
}

export function closePosShift(token: string, shiftId: string, countedCash: string): Promise<PosShiftRow> {
  return request(`/pos/shifts/${shiftId}/close`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ counted_cash: countedCash }),
  });
}

export function openPosSale(
  token: string,
  body: {
    terminal_id: string;
    shift_id: string;
    property_id: string;
    tax_inclusive?: boolean;
    guest_folio_id?: string;
  },
  idempotencyKey?: string,
): Promise<PosSaleRow> {
  return request<PosSaleRow>("/pos/sales", {
    method: "POST",
    headers: { ...auth(token), ...(idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {}) },
    body: JSON.stringify(body),
  });
}

export function addPosSaleLine(
  token: string,
  saleId: string,
  body: {
    description: string;
    quantity: string;
    unit_price: string;
    idempotency_key: string;
    menu_item_id?: string;
    inventory_item_id?: string;
  },
): Promise<{ id: string; line_total: string }> {
  return request(`/pos/sales/${saleId}/lines`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function takePosPayment(
  token: string,
  saleId: string,
  body: { method: string; amount: string; idempotency_key: string },
): Promise<{ id: string; amount: string; status: string }> {
  return request(`/pos/sales/${saleId}/payments`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export interface TenantUserStats {
  total: number;
  active: number;
  invited: number;
  suspended: number;
  removed: number;
  with_roles: number;
}

export function createTenantUser(
  token: string,
  body: {
    email: string;
    password: string;
    display_name?: string;
    role_ids?: string[];
    department_id?: string;
    job_title?: string;
  },
): Promise<{ user_id: string; email: string; membership_id: string; roles: string[] }> {
  return request("/users", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function getTenantUserStats(token: string): Promise<TenantUserStats> {
  return request<TenantUserStats>("/users/stats", { headers: auth(token) });
}

export function resetTenantUserPassword(
  token: string,
  membershipId: string,
  newPassword: string,
): Promise<{ revoked_sessions: number; must_change_password: boolean }> {
  return request(`/users/${membershipId}/reset-password`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ new_password: newPassword }),
  });
}

export interface PosShiftSummary {
  shift_id: string;
  status: string;
  opening_float: string;
  cash_payments: string;
  cash_in: string;
  cash_out: string;
  expected_cash: string;
  counted_cash: string | null;
  cash_variance: string | null;
  movements: { id: string; movement_type: string; amount: string; reason: string; created_at: string }[];
}

export function getPosShift(token: string, shiftId: string): Promise<PosShiftSummary> {
  return request<PosShiftSummary>(`/pos/shifts/${shiftId}`, { headers: auth(token) });
}

export function recordPosCashMovement(
  token: string,
  shiftId: string,
  body: { movement_type: string; amount: string; reason: string },
): Promise<{ id: string; movement_type: string; amount: string }> {
  return request(`/pos/shifts/${shiftId}/cash-movements`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export interface PosShiftReport {
  kind: string;
  shift_id: string;
  terminal_code: string | null;
  status: string;
  opened_at: string;
  closed_at: string | null;
  sales_count: number;
  gross_sales: string;
  discounts: string;
  tax: string;
  service_charge: string;
  tips: string;
  net_sales: string;
  payments: Record<string, { amount: string; count: number }>;
  payment_total: string;
  refunds_amount: string;
  refunds_count: number;
  opening_float: string;
  cash_payments: string;
  cash_in: string;
  cash_out: string;
  expected_cash: string;
  counted_cash: string | null;
  cash_variance: string | null;
  generated_at: string;
}

export function getPosShiftReport(token: string, shiftId: string, kind: "x" | "z"): Promise<PosShiftReport> {
  return request<PosShiftReport>(`/pos/shifts/${shiftId}/report?kind=${kind}`, { headers: auth(token) });
}

export function ensurePosRoles(token: string): Promise<{ id: string; code: string; permissions: string[] }[]> {
  return request("/pos/roles", { method: "POST", headers: auth(token) });
}

export interface PosSaleHistoryRow {
  id: string;
  sale_number: string;
  status: string;
  total_amount: string;
  created_at: string;
  receipt_id: string | null;
}

export interface PosReceiptPayload {
  receipt_id: string | null;
  receipt_number: string | null;
  printed_count: number;
  sale_id: string;
  sale_number: string;
  terminal_code: string | null;
  status: string;
  completed_at: string | null;
  currency_code: string;
  subtotal: string;
  discount: string;
  tax: string;
  service_charge: string;
  tip: string;
  total: string;
  lines: { id: string; description: string; quantity: string; unit_price: string; line_total: string }[];
  payments: { method: string; amount: string; paid_at: string }[];
}

export function listPosSales(token: string, terminalId?: string, limit = 10): Promise<PosSaleHistoryRow[]> {
  const query = new URLSearchParams({ limit: String(limit) });
  if (terminalId) {
    query.set("terminal_id", terminalId);
  }
  return request<PosSaleHistoryRow[]>(`/pos/sales?${query.toString()}`, { headers: auth(token) });
}

export function reprintPosReceipt(token: string, receiptId: string): Promise<PosReceiptPayload> {
  return request<PosReceiptPayload>(`/pos/receipts/${receiptId}/reprint`, {
    method: "POST",
    headers: auth(token),
  });
}

export interface PosConfig {
  tip_distribution: string;
  service_charge_distribution: string;
}

export function getPosConfig(token: string): Promise<PosConfig> {
  return request<PosConfig>("/pos/config", { headers: auth(token) });
}

export function applyPosAdjustments(
  token: string,
  saleId: string,
  body: { tip_amount?: string; service_charge_amount?: string },
): Promise<PosSaleRow> {
  return request<PosSaleRow>(`/pos/sales/${saleId}/adjustments`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export interface HeldSaleRow {
  held_sale_id: string;
  sale_id: string;
  sale_number: string;
  label: string;
  note: string | null;
  total_amount: string;
  held_at: string;
}

export interface PosSaleDetail extends PosSaleRow {
  receipt_id: string | null;
  lines: {
    id: string;
    line_no: number;
    description: string;
    quantity: string;
    unit_price: string;
    line_total: string;
    status: string;
  }[];
  payments: { id: string; payment_seq: number; method: string; amount: string; status: string; paid_at: string }[];
}

export function listHeldSales(token: string, terminalId?: string): Promise<HeldSaleRow[]> {
  const query = terminalId ? `?terminal_id=${terminalId}` : "";
  return request<HeldSaleRow[]>(`/pos/held-sales${query}`, { headers: auth(token) });
}

export function holdPosSale(
  token: string,
  saleId: string,
  body: { label: string; note?: string },
): Promise<{ held_sale_id: string; label: string }> {
  return request(`/pos/sales/${saleId}/hold`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function resumePosSale(
  token: string,
  heldSaleId: string,
  body: { terminal_id: string; shift_id: string },
): Promise<PosSaleRow> {
  return request<PosSaleRow>(`/pos/held-sales/${heldSaleId}/resume`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function getPosSale(token: string, saleId: string): Promise<PosSaleDetail> {
  return request<PosSaleDetail>(`/pos/sales/${saleId}`, { headers: auth(token) });
}

export interface PosRefundRow {
  id: string;
  sale_id: string;
  sale_number: string;
  amount: string;
  status: string;
  reason: string;
  receipt_id: string | null;
  created_at: string;
}

export function createPosRefund(
  token: string,
  saleId: string,
  body: {
    reason: string;
    amount?: string;
    receipt_id?: string;
    lines?: { sale_line_id: string; quantity: string }[];
  },
): Promise<{ id: string; status: string; amount: string }> {
  return request(`/pos/sales/${saleId}/refunds`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function listPosRefunds(token: string, status?: string): Promise<PosRefundRow[]> {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return request<PosRefundRow[]>(`/pos/refunds${query}`, { headers: auth(token) });
}

export function decidePosRefund(
  token: string,
  refundId: string,
  approve: boolean,
): Promise<{ id: string; status: string; amount: string }> {
  return request(`/pos/refunds/${refundId}/decide`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ approve }),
  });
}

export interface MyTenantRow {
  tenant_id: string;
  tenant_code: string;
  tenant_name: string;
  membership_id: string;
}

export function listMyTenants(token: string): Promise<MyTenantRow[]> {
  return request<MyTenantRow[]>("/auth/my-tenants", { headers: auth(token) });
}

export function switchTenant(token: string, tenantId: string): Promise<LoginResponse> {
  return request<LoginResponse>("/auth/switch-tenant", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ tenant_id: tenantId }),
  });
}

export function changePassword(
  token: string,
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  return request("/auth/change-password", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
}

export interface SearchResult {
  type: string;
  id: string;
  label: string;
  sublabel: string;
  url: string;
}

export function globalSearch(token: string, query: string, types?: string): Promise<SearchResult[]> {
  const params = new URLSearchParams({ q: query });
  if (types) params.set("types", types);
  return request<SearchResult[]>(`/search?${params}`, { headers: auth(token) });
}

export interface PropertyLegalEntityRow { id: string; legal_entity_id?: string; relationship_type?: string; is_primary?: boolean; effective_from?: string; effective_to?: string; [key: string]: unknown; }
export function listPropertyLegalEntities(token: string, propertyId: string): Promise<PropertyLegalEntityRow[]> {
  return request<PropertyLegalEntityRow[]>(`/properties/${propertyId}/legal-entity-mappings`, { headers: auth(token) });
}

export function setupPropertyFinance(token: string, propertyId: string, body: { property_id: string; legal_entity_id: string; effective_from: string; accounting_book_code: string; accounting_book_name: string }): Promise<Record<string, unknown>> {
  return request(`/properties/${propertyId}/finance-setup`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function createPropertyLegalEntity(token: string, propertyId: string, body: { legal_entity_id: string; relationship_type: string; is_primary: boolean; effective_from: string; effective_to?: string }): Promise<Record<string, unknown>> {
  return request(`/properties/${propertyId}/legal-entity-mappings`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export interface OrganizationRow { id: string; code: string; name: string; organization_type?: string; status?: string; [key: string]: unknown; }
export function listOrganizations(token: string): Promise<OrganizationRow[]> {
  return request<OrganizationRow[]>("/organizations", { headers: auth(token) });
}

export function createOrganization(token: string, body: { code: string; name: string; organization_type: string }): Promise<Record<string, unknown>> {
  return request("/organizations", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function createLegalEntity(token: string, body: { organization_id: string; code: string; legal_name: string }): Promise<Record<string, unknown>> {
  return request("/legal-entities", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function createProperty(token: string, body: { organization_id: string; code: string; name: string; property_type: string; timezone: string }): Promise<Record<string, unknown>> {
  return request("/properties", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function createDepartment(token: string, propertyId: string, body: { code: string; name: string; department_type: string }): Promise<Record<string, unknown>> {
  return request(`/properties/${propertyId}/departments`, { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export interface AuditLogRow {
  id: string;
  action_code: string;
  resource_type: string | null;
  resource_id: string | null;
  actor_id: string | null;
  performed_at: string;
  result: string;
  details: Record<string, unknown> | null;
}

export function listAuditLog(token: string, limit = 100): Promise<AuditLogRow[]> {
  return request<AuditLogRow[]>(`/audit-log?limit=${limit}`, { headers: auth(token) });
}

export interface PlatformStats {
  users: { total: number; active: number };
  platform_admins: { active: number };
  tenants: Record<string, number>;
}

export function getPlatformStats(token: string): Promise<PlatformStats> {
  return request<PlatformStats>("/platform/stats", { headers: auth(token) });
}

export interface TenantUserDetail {
  membership_id: string;
  user_id: string;
  email: string | null;
  display_name: string | null;
  status: string;
  department_id: string | null;
  department_name?: string | null;
  job_title: string | null;
  roles: string[];
}

export function getTenantUser(token: string, membershipId: string): Promise<TenantUserDetail> {
  return request<TenantUserDetail>(`/users/${membershipId}`, { headers: auth(token) });
}

export function updateTenantUser(
  token: string,
  membershipId: string,
  body: { display_name?: string; department_id?: string; job_title?: string },
): Promise<{ user_id: string; display_name: string; department_id: string | null; job_title: string | null }> {
  return request(`/users/${membershipId}`, {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export interface DepartmentRow {
  id: string;
  property_id: string;
  code: string;
  name: string;
}

export function listDepartments(token: string): Promise<DepartmentRow[]> {
  return request<DepartmentRow[]>("/departments", { headers: auth(token) });
}

export function acceptInvitation(body: {
  email: string;
  password: string;
  tenant_code: string;
  token: string;
}): Promise<{ tenant_id: string; membership_id: string; email: string }> {
  return request("/auth/accept-invitation", { method: "POST", body: JSON.stringify(body) });
}

export interface PermissionRow {
  id: string;
  code: string;
  module_code: string;
}

export function listAllPermissions(token: string): Promise<PermissionRow[]> {
  return request<PermissionRow[]>("/permissions?limit=500", { headers: auth(token) });
}

export interface RoleDetail {
  id: string;
  code: string;
  name: string;
  status: string;
  permission_ids: string[];
}

export function getRole(token: string, roleId: string): Promise<RoleDetail> {
  return request<RoleDetail>(`/roles/${roleId}`, { headers: auth(token) });
}

export function setRolePermissions(
  token: string,
  roleId: string,
  permissionIds: string[],
): Promise<{ role_id: string; permission_ids: string[] }> {
  return request(`/roles/${roleId}/permissions`, {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify({ permission_ids: permissionIds }),
  });
}

export interface InvitationRow {
  id: string;
  email: string;
  status: string;
  expires_at: string;
  created_at: string;
}

export function listInvitations(token: string, statusValue = "pending"): Promise<InvitationRow[]> {
  return request<InvitationRow[]>(`/memberships/invitations?status_value=${encodeURIComponent(statusValue)}`, {
    headers: auth(token),
  });
}

export function revokeInvitation(token: string, invitationId: string): Promise<{ id: string; status: string }> {
  return request(`/memberships/invitations/${invitationId}/revoke`, {
    method: "POST",
    headers: auth(token),
  });
}

export interface TenantSettingRow {
  key: string;
  value: Record<string, unknown>;
  version: number;
}

export function listTenantSettings(token: string): Promise<TenantSettingRow[]> {
  return request<TenantSettingRow[]>("/tenant-settings", { headers: auth(token) });
}

export function setTenantSetting(
  token: string,
  key: string,
  value: Record<string, unknown>,
): Promise<TenantSettingRow> {
  return request<TenantSettingRow>(`/tenant-settings/${encodeURIComponent(key)}`, {
    method: "PUT",
    headers: auth(token),
    body: JSON.stringify({ value }),
  });
}

export function applyPosDiscount(token: string, saleId: string, amount: string): Promise<PosSaleRow> {
  return request<PosSaleRow>(`/pos/sales/${saleId}/discount`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ discount_amount: amount }),
  });
}

export function voidPosSale(token: string, saleId: string, reason?: string): Promise<PosSaleRow> {
  return request<PosSaleRow>(`/pos/sales/${saleId}/void`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ reason }),
  });
}

export interface KitchenTicketLineRow {
  id: string;
  description: string;
  quantity: string;
  prepared_quantity: string;
  status: string;
}

export interface KitchenTicketRow {
  id: string;
  order_number: string;
  station: string;
  status: string;
  created_at: string;
  age_seconds: number;
  lines: KitchenTicketLineRow[];
}

export function listKitchenTickets(token: string, station?: string): Promise<KitchenTicketRow[]> {
  const query = station ? `?station=${encodeURIComponent(station)}` : "";
  return request<KitchenTicketRow[]>(`/kitchen-tickets${query}`, { headers: auth(token) });
}

export function markTicketLinePrepared(
  token: string,
  lineId: string,
  preparedQuantity: string,
): Promise<{ id: string; prepared_quantity: string; status: string }> {
  return request(`/kitchen-ticket-lines/${lineId}/prepared`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify({ prepared_quantity: preparedQuantity }),
  });
}

// Website booking engine
export interface WebsiteConnectionRow {
  id: string;
  property_id: string;
  property_name?: string | null;
  name: string;
  website_domain?: string | null;
  allowed_origins: string[];
  booking_mode: "request_to_book" | "instant_confirmation" | "deposit_confirmation";
  status: "active" | "disabled";
  api_key_prefix: string;
  config: Record<string, unknown>;
  last_used_at?: string | null;
  created_at: string;
  api_key?: string;
}

export interface WebsiteConnectionCreatePayload {
  property_id: string;
  name: string;
  website_domain?: string;
  allowed_origins: string[];
  booking_mode: "request_to_book" | "instant_confirmation" | "deposit_confirmation";
  config: Record<string, unknown>;
}

export interface BookingRequestRow {
  id: string;
  property_id: string;
  property_name?: string | null;
  website_connection_id: string;
  website_connection_name?: string | null;
  reservation_id?: string | null;
  reservation_code?: string | null;
  request_status: string;
  payment_status: string;
  source: string;
  booking_mode: string;
  guest_first_name: string;
  guest_last_name: string;
  guest_email?: string | null;
  guest_phone?: string | null;
  guest_country?: string | null;
  check_in_date: string;
  check_out_date: string;
  adults: number;
  children: number;
  currency_code: string;
  subtotal_amount: string;
  discount_amount: string;
  tax_amount: string;
  total_amount: string;
  deposit_amount: string;
  special_requests?: string | null;
  management_notes?: string | null;
  decline_reason?: string | null;
  hold_expires_at?: string | null;
  created_at: string;
  accommodation_category_name?: string | null;
  accommodation_unit_name?: string | null;
}

export interface BookingRequestEventRow {
  id: string;
  event_type: string;
  from_status?: string | null;
  to_status?: string | null;
  actor_type: string;
  actor_user_id?: string | null;
  message?: string | null;
  payload: Record<string, unknown>;
  created_at: string;
}

export function listWebsiteConnections(token: string, propertyId?: string): Promise<WebsiteConnectionRow[]> {
  const qs = propertyId ? `?property_id=${encodeURIComponent(propertyId)}` : "";
  return request<WebsiteConnectionRow[]>(`/website-connections${qs}`, { headers: auth(token) });
}

export function createWebsiteConnection(token: string, body: WebsiteConnectionCreatePayload): Promise<WebsiteConnectionRow> {
  return request<WebsiteConnectionRow>("/website-connections", {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function updateWebsiteConnection(token: string, id: string, body: Partial<WebsiteConnectionCreatePayload> & { status?: string }): Promise<WebsiteConnectionRow> {
  return request<WebsiteConnectionRow>(`/website-connections/${id}`, {
    method: "PATCH",
    headers: auth(token),
    body: JSON.stringify(body),
  });
}

export function rotateWebsiteConnectionKey(token: string, id: string): Promise<WebsiteConnectionRow> {
  return request<WebsiteConnectionRow>(`/website-connections/${id}/rotate-key`, {
    method: "POST",
    headers: auth(token),
  });
}

export function listBookingRequests(token: string, params?: { property_id?: string; status?: string; source?: string }): Promise<BookingRequestRow[]> {
  const qs = new URLSearchParams();
  if (params?.property_id) qs.set("property_id", params.property_id);
  if (params?.status) qs.set("status", params.status);
  if (params?.source) qs.set("source", params.source);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return request<BookingRequestRow[]>(`/booking-requests${suffix}`, { headers: auth(token) });
}

export function getBookingRequest(token: string, id: string): Promise<BookingRequestRow> {
  return request<BookingRequestRow>(`/booking-requests/${id}`, { headers: auth(token) });
}

export function listBookingRequestEvents(token: string, id: string): Promise<BookingRequestEventRow[]> {
  return request<BookingRequestEventRow[]>(`/booking-requests/${id}/events`, { headers: auth(token) });
}

export function bookingRequestAction(token: string, id: string, action: "review" | "approve" | "confirm" | "decline" | "deposit-paid" | "cancel", body?: { note?: string; reason?: string; reference?: string }): Promise<BookingRequestRow> {
  return request<BookingRequestRow>(`/booking-requests/${id}/${action}`, {
    method: "POST",
    headers: auth(token),
    body: JSON.stringify(body ?? {}),
  });
}

export interface ChannelMappingRow {
  id: string;
  property_id: string;
  connection_id?: string | null;
  provider: string;
  direction: string;
  local_entity_type: string;
  local_entity_id: string;
  external_entity_type: string;
  external_entity_id: string;
  external_entity_name?: string | null;
  is_active: boolean;
  metadata: Record<string, unknown>;
}

export interface ChannelSyncJobRow {
  id: string;
  provider: string;
  direction: string;
  resource_type: string;
  resource_id?: string | null;
  status: string;
  attempts: number;
  last_error?: string | null;
  created_at: string;
}

export function listChannelMappings(token: string): Promise<ChannelMappingRow[]> {
  return request<ChannelMappingRow[]>("/channel-mappings", { headers: auth(token) });
}

export function createChannelMapping(token: string, body: Partial<ChannelMappingRow> & { property_id: string; provider: string; local_entity_type: string; local_entity_id: string; external_entity_type: string; external_entity_id: string }): Promise<{id:string}> {
  return request("/channel-mappings", { method: "POST", headers: auth(token), body: JSON.stringify(body) });
}

export function listChannelSyncJobs(token: string): Promise<ChannelSyncJobRow[]> {
  return request<ChannelSyncJobRow[]>("/channel-sync-jobs", { headers: auth(token) });
}

export function processChannelSyncJobs(token: string): Promise<Record<string, number>> {
  return request("/channel-sync-jobs/process?limit=50", { method: "POST", headers: auth(token) });
}

// --- Room planner / building layout ---
export interface BuildingRow { id: string; property_id: string; code: string; name: string; kind: string; description?: string | null; sort_order: number; status: string; version: number; }
export interface FloorRow { id: string; property_id: string; building_id: string; code: string; name: string; level: number; sort_order: number; status: string; version: number; }
export interface FacilityRow { id: string; property_id: string; building_id?: string | null; floor_id?: string | null; code: string; name: string; kind: string; status: string; description?: string | null; version: number; }
export interface LayoutElementRow { id?: string; element_type: 'room'|'facility'|'shape'|'label'|'wall'|'door'|'window'|'corridor'; ref_type: 'room'|'facility'|'none'; ref_id?: string | null; label?: string | null; x: number; y: number; width: number; height: number; rotation: number; z_index: number; shape: string; style?: Record<string, unknown> | null; points?: Record<string, unknown> | null; locked: boolean; visible: boolean; }
export interface RoomLayoutRow { id: string; property_id: string; building_id?: string | null; floor_id?: string | null; scope_type: string; name: string; status: string; version_no: number; canvas_width: number; canvas_height: number; grid_size: number; background?: Record<string, unknown> | null; published_at?: string | null; elements: LayoutElementRow[]; }
export interface LayoutVersionRow { id: string; version_no: number; status: string; note?: string | null; created_at: string; }
export interface PlannerReservationRow { id: string; code: string; status_code: string; guest_name?: string | null; guest_profile_id?: string | null; accommodation_unit_id?: string | null; check_in_date: string; check_out_date: string; adults: number; children: number; total_amount: number; source: string; version: number; }
export interface PlannerRoomRow { id: string; code: string; name?: string | null; status: string; property_id: string; building_id?: string | null; floor_id?: string | null; floor?: string | null; category_id: string; category_name?: string | null; category_type?: string | null; capacity_adults: number; capacity_children: number; housekeeping_status?: string | null; maintenance_status?: string | null; }
export interface PlannerBoardRow { date_from: string; date_to: string; rooms: PlannerRoomRow[]; reservations: PlannerReservationRow[]; }

export function listBuildings(token: string, propertyId: string): Promise<BuildingRow[]> { return request(`/buildings?property_id=${propertyId}`, { headers: auth(token) }); }
export function createBuilding(token: string, body: Partial<BuildingRow> & {property_id:string; code:string; name:string}): Promise<BuildingRow> { return request('/buildings', { method:'POST', headers: auth(token), body: JSON.stringify(body)}); }
export function updateBuilding(token: string, id: string, body: Partial<BuildingRow>): Promise<BuildingRow> { return request(`/buildings/${id}`, { method:'PATCH', headers: auth(token), body: JSON.stringify(body)}); }
export function listFloors(token: string, propertyId: string, buildingId?: string): Promise<FloorRow[]> { const qs = new URLSearchParams({property_id: propertyId}); if (buildingId) qs.set('building_id', buildingId); return request(`/floors?${qs}`, { headers: auth(token) }); }
export function createFloor(token: string, body: Partial<FloorRow> & {property_id:string; building_id:string; code:string; name:string}): Promise<FloorRow> { return request('/floors', { method:'POST', headers: auth(token), body: JSON.stringify(body)}); }
export function updateFloor(token: string, id: string, body: Partial<FloorRow>): Promise<FloorRow> { return request(`/floors/${id}`, { method:'PATCH', headers: auth(token), body: JSON.stringify(body)}); }
export function listFacilities(token: string, propertyId: string, buildingId?: string, floorId?: string): Promise<FacilityRow[]> { const qs = new URLSearchParams({property_id: propertyId}); if (buildingId) qs.set('building_id', buildingId); if (floorId) qs.set('floor_id', floorId); return request(`/facilities?${qs}`, { headers: auth(token) }); }
export function createFacility(token: string, body: Partial<FacilityRow> & {property_id:string; code:string; name:string}): Promise<FacilityRow> { return request('/facilities', { method:'POST', headers: auth(token), body: JSON.stringify(body)}); }
export function updateFacility(token: string, id: string, body: Partial<FacilityRow>): Promise<FacilityRow> { return request(`/facilities/${id}`, { method:'PATCH', headers: auth(token), body: JSON.stringify(body)}); }
export function getRoomLayout(token: string, params: {property_id:string; scope_type:string; building_id?:string; floor_id?:string}): Promise<RoomLayoutRow | null> { const qs = new URLSearchParams({property_id: params.property_id, scope_type: params.scope_type}); if (params.building_id) qs.set('building_id', params.building_id); if (params.floor_id) qs.set('floor_id', params.floor_id); return request(`/room-layouts?${qs}`, { headers: auth(token) }); }
export function saveRoomLayout(token: string, body: any): Promise<RoomLayoutRow> { return request('/room-layouts', { method:'PUT', headers: auth(token), body: JSON.stringify(body)}); }
export function listLayoutVersions(token: string, layoutId: string): Promise<LayoutVersionRow[]> { return request(`/room-layouts/${layoutId}/versions`, { headers: auth(token) }); }
export function restoreLayoutVersion(token: string, layoutId: string, versionNo: number): Promise<RoomLayoutRow> { return request(`/room-layouts/${layoutId}/versions/${versionNo}/restore`, { method:'POST', headers: auth(token) }); }
export function getPlannerBoard(token: string, params: {property_id:string; date_from:string; date_to:string; building_id?:string; floor_id?:string}): Promise<PlannerBoardRow> { const qs = new URLSearchParams(params as any); return request(`/room-planner/board?${qs}`, { headers: auth(token) }); }
export function updateAccommodationUnit(token: string, id: string, body: any): Promise<any> { return request(`/accommodation-units/${id}`, { method:'PATCH', headers: auth(token), body: JSON.stringify(body)}); }
