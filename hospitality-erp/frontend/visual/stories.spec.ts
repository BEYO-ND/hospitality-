import { expect, test } from "@playwright/test";

const stories = [
  ["button", "ui-button--primary"],
  ["badge", "ui-badge--reservation-statuses"],
  ["feedback", "ui-input--feedback-states"],
  ["foundations-colors", "foundations-overview--colors"],
  ["foundations-type", "foundations-overview--type-scale"],
  ["foundations-controls", "foundations-overview--controls"],
] as const;

for (const [name, storyId] of stories) {
  test(`visual: ${name}`, async ({ page }) => {
    await page.goto(`/iframe.html?id=${storyId}`);
    await page.waitForSelector("#storybook-root");
    await expect(page.locator("#storybook-root")).toHaveScreenshot(`${name}.png`);
  });
}
