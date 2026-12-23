import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  retries: process.env.CI ? 1 : 0,
  use: {
    baseURL: "http://127.0.0.1:8799",
    trace: "retain-on-failure",
  },
  webServer: {
    command:
      "cd .. && SWATH_STATIC_DIR=web/.output/public SWATH_DATA_MODE=replay SWATH_RATE_LIMIT_PER_MIN=0 uv run uvicorn swath.api.app:create_app --factory --host 127.0.0.1 --port 8799",
    url: "http://127.0.0.1:8799/health",
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  },
});
