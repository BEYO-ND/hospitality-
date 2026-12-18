/**
 * Minimal i18n layer: English messages in one dictionary, `t(key, params)` for
 * lookup and `{name}` interpolation. Additional locales can be added as another
 * dictionary without touching the components.
 */
export const messages = {
  "app.name": "Hospitality ERP",
  "login.email": "Email",
  "login.password": "Password",
  "login.tenantCode": "Tenant code",
  "login.tenantHint": "Shown in your invitation or by your administrator",
  "login.submit": "Sign in",
  "login.busy": "Signing in...",
  "login.error.credentials": "Email, password or tenant code is incorrect.",
  "login.error.membership": "This account has no active membership in that tenant.",
  "login.error.server": "The server is unavailable. Try again later.",
  "login.error.network": "Cannot reach the server.",
  "login.error.generic": "Login failed",
  "common.balance": "Balance: {amount}",
} as const;

export type MessageKey = keyof typeof messages;

export function t(key: MessageKey, params?: Record<string, string | number>): string {
  const template: string = messages[key] ?? key;
  if (!params) {
    return template;
  }
  return template.replace(/\{(\w+)\}/g, (_match, name: string) =>
    params[name] === undefined ? `{${name}}` : String(params[name]),
  );
}
