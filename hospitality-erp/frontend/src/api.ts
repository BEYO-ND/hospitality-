const BASE = "/api/v1";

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
  check_in_date: string;
  check_out_date: string;
  accommodation_unit_id: string | null;
  total_amount: string;
}

export interface FolioDetail {
  folio: { id: string; code: string; status: string };
  balance: string;
  lines: { id: string; line_type: string; amount: string; status: string }[];
  payments: { id: string; method: string; amount: string; status: string }[];
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init.headers ?? {}) },
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status}: ${detail}`);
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
