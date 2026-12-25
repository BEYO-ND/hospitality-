const DEFAULT_CURRENCY = "LKR";

function toNumber(value: string | number): number {
  return typeof value === "number" ? value : Number(value);
}

export function formatMoney(value: string | number | null | undefined, currency: string = DEFAULT_CURRENCY): string {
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

export function formatTime(value: string | Date | null | undefined): string {
  if (!value) {
    return "—";
  }
  const date = value instanceof Date ? value : new Date(typeof value === "string" && /^\d{1,2}:\d{2}/.test(value) ? `1970-01-01T${value}` : value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return new Intl.DateTimeFormat(undefined, { timeStyle: "short" }).format(date);
}

/** Normalizes a user-entered amount to a plain decimal string ("1,200.5" -> "1200.50"). */
export function normalizeAmount(value: string): string {
  const cleaned = value.replace(/[^0-9.-]/g, "");
  const amount = Number(cleaned);
  if (cleaned === "" || Number.isNaN(amount)) {
    return value.trim();
  }
  return amount.toFixed(2);
}

/** Locale-aware plain number (no currency symbol). */
export function formatNumber(value: number, options: Intl.NumberFormatOptions = {}): string {
  return new Intl.NumberFormat(undefined, options).format(value);
}

/** Grouped decimal for editable money fields; invalid input is returned as-is. */
export function formatAmount(value: string | number, fractionDigits = 2): string {
  if (typeof value === "string" && value.trim() === "") {
    return value;
  }
  const amount = toNumber(value);
  if (Number.isNaN(amount)) {
    return String(value);
  }
  return formatNumber(amount, {
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  });
}

/** A percentage given as a whole number (12.5 -> "12.5%"). */
export function formatPercent(value: number, fractionDigits = 1): string {
  return new Intl.NumberFormat(undefined, {
    style: "percent",
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(value / 100);
}

/** Turns a system code such as "reservation.confirmed" into "Reservation Confirmed". */
export function humanizeCode(value: string): string {
  return value
    .replace(/[._-]+/g, " ")
    .trim()
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

/** The locale's symbol for a currency ("€", "$", ...). */
export function currencySymbol(currency: string = DEFAULT_CURRENCY): string {
  if (currency === "LKR") {
    return "LKR";
  }
  const parts = new Intl.NumberFormat(undefined, { style: "currency", currency }).formatToParts(0);
  return parts.find((part) => part.type === "currency")?.value ?? currency;
}
