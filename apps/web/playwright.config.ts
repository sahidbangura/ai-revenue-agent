import { defineConfig, devices } from "@playwright/test";

const apiCommand =
  process.platform === "win32"
    ? "apps\\api\\.venv\\Scripts\\uvicorn app.main:app --app-dir apps/api --host 0.0.0.0 --port 8000"
    : "apps/api/.venv/bin/uvicorn app.main:app --app-dir apps/api --host 0.0.0.0 --port 8000";

export default defineConfig({
  testDir: "../../tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: "list",
  use: {
    baseURL: "http://localhost:3000",
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: [
    {
      command: apiCommand,
      url: "http://localhost:8000/health",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        DATABASE_URL: "postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent",
        JWT_SECRET: "test-jwt-secret",
        APP_ENV: "development",
      },
    },
    {
      command: "npm run dev --workspace @rap/web",
      url: "http://localhost:3000",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        API_URL: "http://localhost:8000",
      },
    },
  ],
});
