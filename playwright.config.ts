import { defineConfig, devices } from "@playwright/test";

const baseURL = process.env.CAMPUS_E2E_ORIGIN ?? "http://127.0.0.1:3000";

export default defineConfig({
  testDir: "tests",
  testMatch: "**/*.spec.ts",
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  use: {
    baseURL,
    launchOptions: { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE },
  },
  webServer: {
    command: "npm run start", url: baseURL, timeout: 60_000,
    env: { PORT: new URL(baseURL).port || "3000" },
  },
});
