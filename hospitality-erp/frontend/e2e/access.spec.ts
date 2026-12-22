import { expect, test } from "@playwright/test";
import { goTo, installApiMocks, login } from "./helpers";

test("creates a role and filters the table", async ({ page }) => {
  await installApiMocks(page, {
    permissions: ["identity.role.read", "identity.membership.read", "identity.role.create"],
    roles: [
      { id: "role-1", code: "owner", name: "Owner", status: "active" },
      { id: "role-2", code: "auditor", name: "Auditor", status: "active" },
    ],
  });
  await login(page);
  await goTo(page, "access");

  const rolesTable = page.getByRole("table").first();
  await expect(rolesTable.getByText("owner", { exact: true })).toBeVisible();

  await page.getByPlaceholder("Code").fill("night-auditor");
  await page.getByPlaceholder("Name").first().fill("Night Auditor");
  await page.getByRole("button", { name: "Create role" }).click();
  await expect(rolesTable.getByText("night-auditor", { exact: true })).toBeVisible();

  await page.getByLabel("Search").first().fill("night-auditor");
  await expect(rolesTable.getByText("night-auditor", { exact: true })).toBeVisible();
  await expect(rolesTable.getByText("owner", { exact: true })).not.toBeVisible();
});
