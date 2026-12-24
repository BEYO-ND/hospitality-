import { expect, test } from "@playwright/test";
import { goTo, installApiMocks, login } from "./helpers";

test("rings up a product and charges the sale", async ({ page }) => {
  await installApiMocks(page, {
    permissions: ["pos.sale.create", "pos.sale.read", "pos.payment.take", "pos.shift.open", "pos.terminal.manage"],
    terminals: [{ id: "term-1", code: "T1", name: "Front till", status: "active", open_shift_id: "shift-1" }],
    products: [
      { id: "prod-1", code: "ESP", name: "Espresso", item_type: "beverage", price: "2.0000", inventory_item_id: null },
    ],
  });
  await login(page);
  await goTo(page, "pos");

  const charge = page.getByRole("button", { name: /charge/i });
  await expect(charge).toBeDisabled();
  await page
    .getByRole("button", { name: /espresso/i })
    .first()
    .click();
  await expect(page.getByText(/1 ×/)).toBeVisible();

  const saleRequest = page.waitForRequest(
    (request) => request.url().includes("/pos/sales") && request.method() === "POST",
  );
  await charge.click();
  const request = await saleRequest;
  expect(request.headers()["idempotency-key"]).toBeTruthy();
  await expect(page.getByText(/last sale/i)).toBeVisible();
});
