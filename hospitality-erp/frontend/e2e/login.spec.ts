import { expect, test } from "@playwright/test";
import { installApiMocks, login } from "./helpers";

test("signs in and reaches the dashboard shell", async ({ page }) => {
  await installApiMocks(page);
  await login(page);
  await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toContainText("Dashboard");
});

test("login page stays polished and usable on a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 740 });
  await page.goto("/");

  await expect(page.getByRole("heading", { name: /where every stay/i })).toBeVisible();
  await expect(page.getByLabel(/email/i)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});

test("mobile dashboard exposes the property switcher without horizontal overflow", async ({ page }) => {
  await installApiMocks(page);
  await page.setViewportSize({ width: 320, height: 740 });
  await login(page);

  await expect(page.locator("#property-switcher-mobile")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});
