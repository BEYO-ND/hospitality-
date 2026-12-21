import { expect, test, type Page } from "@playwright/test";

const BASE = "http://localhost:4173";
const daysAgo = (days: number) => new Date(Date.now() - days * 86_400_000).toISOString().slice(0, 10);

const session = {
  access_token: "visual-token",
  refresh_token: "visual-refresh",
  token_type: "bearer",
  expires_in: 900,
  tenant_id: "11111111-2222-3333-4444-555555555555",
  membership_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
};

const permissions = [
  "pms.reservation.read",
  "guests.folio.read",
  "operations.housekeeping.read",
  "operations.room_status.read",
  "inventory.balance.read",
  "inventory.movement.read",
  "procurement.request.read",
  "procurement.order.read",
  "laundry.job.read",
  "finance.journal.read",
  "finance.ap_invoice.read",
  "platform.subscription.read",
  "platform.billing.read",
  "identity.role.read",
  "identity.membership.read",
  "notifications.template.read",
  "notifications.send",
  "reporting.read",
];

async function mockApi(page: Page) {
  await page.route("**/api/v1/**", async (route) => {
    const url = route.request().url();
    if (url.includes("/me/permissions")) {
      return route.fulfill({ json: permissions });
    }
    if (url.includes("/properties")) {
      return route.fulfill({
        json: [
          { id: "p1", code: "GRD", name: "Grand Hotel", property_type: "hotel", status: "active" },
          { id: "p2", code: "BCH", name: "Beach House", property_type: "resort", status: "active" },
        ],
      });
    }
    if (url.includes("/accommodation-units")) {
      return route.fulfill({
        json: Array.from({ length: 40 }, (_, index) => ({
          id: `u${index}`,
          property_id: "p1",
          accommodation_category_id: "c1",
          code: `R${index}`,
          name: null,
          status: "active",
        })),
      });
    }
    if (url.includes("/reservations")) {
      return route.fulfill({
        json: [
          {
            id: "r1",
            code: "RSV-1042",
            status_code: "confirmed",
            check_in_date: daysAgo(-1),
            check_out_date: daysAgo(-4),
            accommodation_unit_id: "u1",
            total_amount: "540.0000",
          },
          {
            id: "r2",
            code: "RSV-1043",
            status_code: "checked_in",
            check_in_date: daysAgo(1),
            check_out_date: daysAgo(-2),
            accommodation_unit_id: "u2",
            total_amount: "320.0000",
          },
          {
            id: "r3",
            code: "RSV-1044",
            status_code: "tentative",
            check_in_date: daysAgo(-8),
            check_out_date: daysAgo(-10),
            accommodation_unit_id: null,
            total_amount: "260.0000",
          },
        ],
      });
    }
    if (url.includes("/reports/occupancy")) {
      return route.fulfill({
        json: Array.from({ length: 14 }, (_, index) => [
          { property_id: "p1", stay_date: daysAgo(13 - index), rooms_occupied: 26 + ((index * 7) % 12) },
          { property_id: "p2", stay_date: daysAgo(13 - index), rooms_occupied: 6 + ((index * 5) % 8) },
        ]).flat(),
      });
    }
    if (url.includes("/journal-entries")) {
      return route.fulfill({
        json: [
          { id: "j1", journal_number: "JE-2026-041", posting_date: "2026-12-18", status: "draft", source_module: "ui" },
          {
            id: "j2",
            journal_number: "JE-2026-040",
            posting_date: "2026-12-17",
            status: "posted",
            source_module: "ui",
          },
        ],
      });
    }
    if (url.includes("/ap-invoices")) {
      return route.fulfill({
        json: [
          { id: "ap1", invoice_number: "AP-1042", total: "1240.0000", balance: "640.0000", status: "partially_paid" },
        ],
      });
    }
    if (url.includes("/finance-payments")) {
      return route.fulfill({
        json: [{ id: "pay1", payment_type: "ap", direction: "outbound", amount: "600.0000", status: "approved" }],
      });
    }
    if (url.includes("/notification-templates")) {
      return route.fulfill({
        json: [
          { id: "tpl-1", code: "welcome", name: "Welcome email", channel: "email", is_active: true },
          { id: "tpl-2", code: "late-checkout", name: "Late checkout", channel: "sms", is_active: true },
        ],
      });
    }
    if (/\/notifications(\?|$)/.test(url)) {
      return route.fulfill({
        json: [
          {
            id: "n-1",
            template_id: "tpl-1",
            recipient_code: "guest@example.com",
            status: "queued",
            created_at: "2026-12-20T10:00:00Z",
            read_at: null,
          },
          {
            id: "n-2",
            template_id: "tpl-2",
            recipient_code: "+94 77 000 0000",
            status: "sent",
            created_at: "2026-12-19T16:30:00Z",
            read_at: "2026-12-19T17:00:00Z",
          },
        ],
      });
    }
    if (url.includes("/roles")) {
      return route.fulfill({
        json: [
          { id: "r1", code: "owner", name: "Owner", status: "active" },
          { id: "r2", code: "front-desk", name: "Front desk", status: "active" },
        ],
      });
    }
    if (url.includes("/memberships")) {
      return route.fulfill({ json: [{ id: "m1", user_id: "user-9f2c1a", status: "active" }] });
    }
    if (url.includes("/housekeeping-tasks")) {
      return route.fulfill({
        json: [
          {
            id: "h1",
            task_number: "HK-318",
            status: "pending",
            accommodation_unit_id: "unit-204",
            assigned_to_employee_id: null,
          },
          {
            id: "h2",
            task_number: "HK-317",
            status: "completed",
            accommodation_unit_id: "unit-118",
            assigned_to_employee_id: "emp-42",
          },
        ],
      });
    }
    if (url.includes("/laundry-jobs")) {
      return route.fulfill({
        json: [
          { id: "l1", job_number: "LJ-77", service_mode: "internal", status: "in_progress", total_cost: "84.0000" },
        ],
      });
    }
    if (url.includes("/purchase-requests")) {
      return route.fulfill({ json: [{ id: "pr1", request_number: "PR-31", status: "submitted" }] });
    }
    if (url.includes("/purchase-orders")) {
      return route.fulfill({ json: [{ id: "po1", order_number: "PO-12", status: "draft" }] });
    }
    if (url.includes("/stock-balances")) {
      return route.fulfill({
        json: [{ item_id: "item-1", warehouse_id: "wh-1", quantity: "480.0000", average_cost: "19.0000" }],
      });
    }
    if (url.includes("/stock-movements")) {
      return route.fulfill({
        json: [{ id: "sm1", movement_type: "receipt", quantity: "100.0000", unit_cost: "18.5000" }],
      });
    }
    if (url.includes("/platform-tenants")) {
      return route.fulfill({
        json: [{ id: "t1", code: "grand", name: "Grand Hotel Group", status: "active", region_code: "eu-west" }],
      });
    }
    if (url.includes("/platform-admins")) {
      return route.fulfill({ json: [{ id: "pa1", user_id: "user-1", status: "active" }] });
    }
    if (url.includes("/subscriptions")) {
      return route.fulfill({
        json: [{ id: "sub-1", status: "active", base_amount: "250.0000", billing_interval: "monthly" }],
      });
    }
    if (url.includes("/billing-periods")) {
      return route.fulfill({ json: [{ id: "bp1", year: 2026, month: 12, status: "open" }] });
    }
    if (url.includes("/payroll-runs")) {
      return route.fulfill({
        json: [{ id: "run-1", run_number: "PAY-9", status: "calculated", total_net: "12840.0000" }],
      });
    }
    if (url.includes("/orders")) {
      return route.fulfill({
        json: [{ id: "o1", order_number: "ORD-552", status_code: "submitted", total_amount: "96.5000" }],
      });
    }
    if (url.includes("/reports/revenue")) {
      return route.fulfill({
        json: Array.from({ length: 30 }, (_, index) =>
          ["room_charge", "restaurant", "spa"].map((lineType, typeIndex) => ({
            property_id: "p1",
            business_date: daysAgo(29 - index),
            line_type: lineType,
            amount: String(400 + typeIndex * 180 + (index % 5) * 60),
          })),
        ).flat(),
      });
    }
    return route.fulfill({ json: [] });
  });
}

test.beforeEach(async ({ page }) => {
  await mockApi(page);
  await page.addInitScript(
    (value) => sessionStorage.setItem("hospitality-session", value),
    JSON.stringify({ state: { session }, version: 0 }),
  );
});

const pages = [
  ["home", "#home", /^home$/i],
  ["reservations", "#reservations", /reservations/i],
  ["folio", "#folio", /^folio$/i],
  ["housekeeping", "#housekeeping", /^housekeeping$/i],
  ["restaurant", "#restaurant", /^restaurant$/i],
  ["inventory", "#inventory", /^inventory$/i],
  ["procurement", "#procurement", /^procurement$/i],
  ["laundry", "#laundry", /^laundry$/i],
  ["finance", "#finance", /^finance$/i],
  ["billing", "#billing", /saas billing/i],
  ["hr", "#hr", /payroll/i],
  ["platform", "#platform", /platform administration/i],
  ["notifications", "#notifications", /^notifications$/i],
  ["access", "#access", /^access$/i],
  ["reports", "#reports", /^reports$/i],
  ["permissions", "#permissions", /^permissions$/i],
] as const;

/** Dark baselines for the three representative shell pages. */
const darkPages = pages.filter(([name]) => ["home", "reservations", "reports"].includes(name));

for (const [name, route, heading] of pages) {
  test(`page: ${name}`, async ({ page }) => {
    await page.goto(`${BASE}/${route}`);
    await expect(page.getByRole("heading", { name: heading }).first()).toBeVisible();
    await page.evaluate(() =>
      Promise.race([document.fonts.ready, new Promise((resolve) => setTimeout(resolve, 3000))]),
    );
    // Let the KPI count-up and any entrance animations finish before capturing.
    await page.waitForTimeout(700);
    await expect(page).toHaveScreenshot(`${name}.png`, { fullPage: false, timeout: 30_000 });
  });
}

test("overlay: command palette", async ({ page }) => {
  await page.goto(`${BASE}/#home`);
  await expect(page.getByRole("heading", { name: "Home" }).first()).toBeVisible();
  await page.keyboard.press("Control+k");
  const input = page.getByPlaceholder(/jump to/i);
  await expect(input).toBeVisible();
  await page.keyboard.type("fin");
  await expect(input).toHaveValue("fin");
  await expect(page).toHaveScreenshot("command-palette.png", { fullPage: false, timeout: 30_000 });
});

test("page: login", async ({ page }) => {
  // No session for the auth screen.
  await page.addInitScript(() => sessionStorage.removeItem("hospitality-session"));
  await page.goto(BASE);
  await expect(page.getByRole("heading", { name: "Hospitality ERP" })).toBeVisible();
  await page.evaluate(() => Promise.race([document.fonts.ready, new Promise((resolve) => setTimeout(resolve, 3000))]));
  // Let the KPI count-up and any entrance animations finish before capturing.
  await page.waitForTimeout(700);
  await expect(page).toHaveScreenshot("login.png", { fullPage: false, timeout: 30_000 });
});

test.describe("dark theme", () => {
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() =>
      localStorage.setItem("hospitality-theme", JSON.stringify({ state: { theme: "dark" }, version: 0 })),
    );
  });

  for (const [name, route, heading] of darkPages) {
    test(`dark page: ${name}`, async ({ page }) => {
      await page.goto(`${BASE}/${route}`);
      await expect(page.getByRole("heading", { name: heading }).first()).toBeVisible();
      // Let the KPI count-up and any entrance animations finish before capturing.
      await page.waitForTimeout(700);
      await expect(page).toHaveScreenshot(`${name}-dark.png`, { fullPage: false, timeout: 30_000 });
    });
  }
});
