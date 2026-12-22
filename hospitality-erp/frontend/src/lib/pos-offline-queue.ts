/** Durable queue of sales rung up while the POS is offline. */

export interface QueuedSale {
  clientKey: string;
  createdAt: string;
  terminalId: string;
  shiftId: string;
  propertyId: string;
  lines: { description: string; quantity: number; unitPrice: string; menuItemId?: string; inventoryItemId?: string }[];
  tenders: { method: string; amount: number }[];
  taxInclusive: boolean;
  guestFolioId?: string | null;
  discount: number;
  tipAmount: number;
  serviceCharge: number;
}

function storageKey(scope: string): string {
  return `pos-offline-queue:${scope}`;
}

export function newClientKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `sale-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function readQueue(scope: string): QueuedSale[] {
  try {
    const raw = localStorage.getItem(storageKey(scope));
    const parsed = raw ? (JSON.parse(raw) as unknown) : [];
    return Array.isArray(parsed) ? (parsed as QueuedSale[]) : [];
  } catch {
    return [];
  }
}

export function writeQueue(scope: string, queue: QueuedSale[]): void {
  try {
    localStorage.setItem(storageKey(scope), JSON.stringify(queue));
  } catch {
    // Storage can be unavailable (private mode): the sale stays in memory.
  }
}

export function enqueueSale(scope: string, sale: QueuedSale): QueuedSale[] {
  const next = [...readQueue(scope), sale];
  writeQueue(scope, next);
  return next;
}

export function dequeueSale(scope: string, clientKey: string): QueuedSale[] {
  const next = readQueue(scope).filter((sale) => sale.clientKey !== clientKey);
  writeQueue(scope, next);
  return next;
}

/** A fetch-level failure (offline, DNS, connection refused) - safe to queue and replay. */
export function isNetworkError(error: unknown): boolean {
  if (error instanceof TypeError) {
    return true;
  }
  const message = error instanceof Error ? error.message : String(error);
  return /failed to fetch|networkerror|network request failed|load failed/i.test(message);
}
