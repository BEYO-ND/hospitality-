/**
 * Actionable guidance for an API error message ("409: Unit is blocked").
 * Returns null when the message carries no recognizable status.
 */
export function errorHint(message: string): string | null {
  const status = Number(/^(\d{3}):/.exec(message)?.[1]);
  if (Number.isNaN(status)) {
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
  if (status === 409) {
    return "The record changed since you loaded it. Refresh and try again.";
  }
  if (status >= 500) {
    return "The server had a problem. Try again in a moment.";
  }
  return null;
}
