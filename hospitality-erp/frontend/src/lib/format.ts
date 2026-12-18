const DEFAULT_CURRENCY = "EUR";

function toNumber(value: string | number): number {
  return typeof value === "number" ? value : Number(value);
}

export function formatMoney(
  value: string | number | null | undefined,
  currency: string = DEFAULT_CURRENCY,
): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const amount = toNumber(value);
  if (Number.isNaN(amount)) {
    return String(value);
  }
  return new Intl.NumberFormat(undefined, {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

export function formatDate(value: string | Date | null | undefined): string {
  if (!value) {
    return "—";
  }
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
}

export function formatDateTime(value: string | Date | null | undefined, timeZone?: string): string {
  if (!value) {
    return "—";
  }
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short", timeZone }).format(date);
}
