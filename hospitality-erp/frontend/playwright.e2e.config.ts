import { defineConfig } from "@playwright/test";

const APP_URL = "http://127.0.0.1:4180";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  reporter: "list",
  use: {
    baseURL: APP_URL,
    headless: true,
    channel: process.env.CI ? undefined : "chrome",
    viewport: { width: 1280, height: 800 },
  },
  webServer: {
    command: "npm run dev -- --port 4180 --host 127.0.0.1 --strictPort",
    url: APP_URL,
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
