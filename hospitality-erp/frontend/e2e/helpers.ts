import { expect, type Page } from "@playwright/test";

export const session = {
  access_token: "test-token",
  refresh_token: "test-refresh",
  token_type: "bearer",
  expires_in: 900,
  tenant_id: "tenant-1",
  membership_id: "membership-1",
};

interface Mocks {
  permissions?: string[];
  roles?: unknown[];
  terminals?: unknown[];
  products?: unknown[];
}

/**
 * Deterministic API for the E2E flows: the UI, routing, forms and tables are
 * real, only the backend is stubbed at the network boundary.
 */
export async function installApiMocks(page: Page, mocks: Mocks = {}): Promise<void> {
  const permissions = mocks.permissions ?? [];
  const roles = [...(mocks.roles ?? [])];
  const terminals = mocks.terminals ?? [];
  const products = mocks.products ?? [];

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname.replace("/api/v1", "");
    const method = request.method();
    const json = (body: unknown, status = 200) =>
      route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });

    if (path === "/auth/login" && method === "POST") {
      return json(session);
    }
    if (path === "/me/permissions") {
      return json(permissions);
    }
    if (path === "/properties") {
      return json([{ id: "prop-1", code: "P1", name: "Hotel One", property_type: "hotel", status: "active" }]);
    }
    if (path === "/roles" && method === "GET") {
      return json(roles);
    }
    if (path === "/roles" && method === "POST") {
      const body = request.postDataJSON() as { code: string; name: string };
      const created = { id: "role-new", code: body.code, name: body.name, status: "active" };
      roles.push(created);
      return json(created, 201);
    }
    if (path === "/memberships") {
      return json([
        { id: "membership-1", user_id: "user-1", email: "admin@example.com", display_name: "Admin", status: "active" },
      ]);
    }
    if (path === "/pos/terminals") {
      return json(terminals);
    }
    if (path === "/pos/products") {
      return json(products);
    }
    if (path === "/pos/config") {
      return json({ tip_distribution: "pooled", service_charge_distribution: "house" });
    }
    if (path.startsWith("/pos/shifts/")) {
      return json({
        shift_id: "shift-1",
        status: "open",
        opening_float: "100.0000",
        cash_payments: "0.0000",
        cash_in: "0.0000",
        cash_out: "0.0000",
        expected_cash: "100.0000",
        counted_cash: null,
        cash_variance: null,
        movements: [],
      });
    }
    if (path === "/pos/sales" && method === "POST") {
      return json({
        id: "sale-1",
        sale_number: "S-1",
        status: "held",
        subtotal_amount: "2.0000",
        discount_amount: "0.0000",
        tax_amount: "0.0000",
        total_amount: "2.0000",
        held_at: null,
        completed_at: null,
        voided_at: null,
      });
    }
    if (/^\/pos\/sales\/[^/]+\/lines$/.test(path) && method === "POST") {
      return json({ id: "line-1", line_total: "2.0000" }, 201);
    }
    if (/^\/pos\/sales\/[^/]+\/payments$/.test(path) && method === "POST") {
      return json({ id: "pay-1", amount: "2.0000", status: "captured" }, 201);
    }
    if (path.startsWith("/pos/sales") || path.startsWith("/pos/held-sales") || path.startsWith("/pos/refunds")) {
      return json([]);
    }
    if (path === "/notifications") {
      return json([]);
    }
    return method === "GET" ? json([]) : json({});
  });
}

export async function login(page: Page, email = "admin@example.com"): Promise<void> {
  await page.goto("/");
  await page.locator('input[type="email"]').fill(email);
  await page.locator('input[autocomplete="current-password"]').fill("secret-password");
  await page.locator('input[autocomplete="organization"]').fill("demo");
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toBeVisible();
}

export async function goTo(page: Page, view: string): Promise<void> {
  await page.evaluate((target) => {
    window.location.hash = target;
  }, view);
}
