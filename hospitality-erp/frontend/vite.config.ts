import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");

  return {
    plugins: [react()],
    server: {
      proxy: {
        // In Docker the API is reachable at http://api:8000; locally it defaults to localhost.
        "/api": env.VITE_API_PROXY_TARGET || "http://localhost:8000",
      },
    },
    test: {
      environment: "jsdom",
      globals: true,
      setupFiles: "./src/test-setup.ts",
      testTimeout: 30000,
      exclude: ["node_modules", "dist", "storybook-static", "visual/**", "e2e/**"],
      coverage: {
        provider: "v8",
        include: ["src/**/*.{ts,tsx}"],
        exclude: ["src/**/*.test.{ts,tsx}", "src/**/*.stories.tsx", "src/api/schema.d.ts", "src/test/**"],
        reporter: ["text-summary", "lcov"],
        thresholds: {
          lines: 85,
          functions: 60,
          branches: 84,
          statements: 85,
        },
      },
    },
  };
});
