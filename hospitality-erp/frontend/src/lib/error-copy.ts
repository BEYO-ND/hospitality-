import { t } from "../i18n/messages";

/**
 * Actionable guidance for an API error message ("409: Unit is blocked").
 * Returns null when the message carries no recognizable status.
 */
export function errorHint(message: string): string | null {
  const status = Number(/^(\d{3}):/.exec(message)?.[1]);
  if (Number.isNaN(status)) {
    if (/network|failed to fetch|offline/i.test(message)) {
      return "Check your connection, then try again.";
    }
    return null;
  }
  if (status === 400 || status === 422) {
    return "Some values were rejected. Check the highlighted fields and try again.";
  }
  if (status === 401) {
    return "Your session expired. Sign in again to continue.";
  }
  if (status === 403) {
    return "You don't have permission for this. Ask a tenant administrator.";
  }
  if (status === 404) {
    return "That record no longer exists. Refresh the page to see the latest data.";
  }
  if (status === 405) {
    return "This action is not supported here.";
  }
  if (status === 409) {
    return "The record changed since you loaded it. Refresh and try again.";
  }
  if (status === 413) {
    return "That request was too large. Reduce the amount of data and retry.";
  }
  if (status === 429) {
    return "Too many requests. Wait a moment, then try again.";
  }
  if (status >= 500) {
    return "The server had a problem. Try again in a moment.";
  }
  if (status >= 400) {
    return "The request was rejected. Check the details and try again.";
  }
  return null;
}

/** A short, readable message for any thrown value. */
export function errorMessage(error: unknown): string {
  if (error instanceof Error) {
    return error.message || t("ui.somethingWrong");
  }
  if (typeof error === "string" && error.trim()) {
    return error;
  }
  return t("ui.somethingWrong");
}
