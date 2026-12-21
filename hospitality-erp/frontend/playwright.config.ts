import { defineConfig } from "@playwright/test";

const APP_URL = "http://localhost:4173";

export default defineConfig({
  testDir: "./visual",
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  reporter: "list",
  expect: {
    toHaveScreenshot: { maxDiffPixelRatio: 0.02 },
  },
  webServer: [
    {
      command: "python3 -m http.server 6007 --directory storybook-static",
      url: "http://127.0.0.1:6007/iframe.html",
      reuseExistingServer: true,
      timeout: 60_000,
    },
    {
      command: "npm run dev -- --port 4173 --strictPort",
      url: APP_URL,
      reuseExistingServer: true,
      timeout: 60_000,
    },
  ],
  projects: [
    {
      name: "storybook",
      testMatch: /stories\.spec\.ts/,
      use: {
        channel: "chrome",
        headless: true,
        viewport: { width: 1280, height: 800 },
        baseURL: "http://127.0.0.1:6007",
      },
    },
    {
      name: "app-desktop",
      testMatch: /app\.spec\.ts/,
      use: { channel: "chrome", headless: true, viewport: { width: 1440, height: 900 } },
    },
    {
      name: "app-tablet",
      testMatch: /app\.spec\.ts/,
      use: { channel: "chrome", headless: true, viewport: { width: 768, height: 1024 } },
    },
    {
      name: "app-mobile",
      testMatch: /app\.spec\.ts/,
      use: { channel: "chrome", headless: true, viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true },
    },
  ],
});
