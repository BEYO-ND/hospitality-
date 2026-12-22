import { expect, test } from "@playwright/test";
import { installApiMocks, login } from "./helpers";

test("signs in and reaches the dashboard shell", async ({ page }) => {
  await installApiMocks(page);
  await login(page);
  await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toContainText("Dashboard");
});
