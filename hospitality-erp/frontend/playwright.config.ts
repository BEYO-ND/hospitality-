import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./visual",
  fullyParallel: false,
  reporter: "list",
  use: {
    channel: "chrome",
    headless: true,
    viewport: { width: 1280, height: 800 },
    baseURL: "http://127.0.0.1:6007",
  },
  webServer: {
    command: "python3 -m http.server 6007 --directory storybook-static",
    url: "http://127.0.0.1:6007/iframe.html",
    reuseExistingServer: true,
    timeout: 60_000,
  },
  expect: {
    toHaveScreenshot: { maxDiffPixelRatio: 0.02 },
  },
});
