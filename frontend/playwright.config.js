import { defineConfig } from "@playwright/test";
process.env.UI_TEST_PORT ??= String(20000 + (process.pid % 8000));
export default defineConfig({
  testDir: "tests",
  workers: 1,
  timeout: 60000,
  globalSetup: "./tests/setup.js",
  use: {
    actionTimeout: 8000,
    baseURL: "http://127.0.0.1:" + (Number(process.env.UI_TEST_PORT) + 8000),
    channel: process.env.BROWSER_CHANNEL || undefined,
  },
});
