import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  use: {
    baseURL: "http://127.0.0.1:5173",
    channel: process.env.CI ? undefined : "chrome",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command:
        "if [ -x ../.venv/bin/python ]; then ../.venv/bin/python -m uvicorn backend.tests.e2e_app:app --app-dir .. --host 127.0.0.1 --port 8765; else python -m uvicorn backend.tests.e2e_app:app --app-dir .. --host 127.0.0.1 --port 8765; fi",
      url: "http://127.0.0.1:8765/health",
      reuseExistingServer: true,
    },
    {
      command: "npm run dev -- --host 127.0.0.1",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: true,
      env: { VITE_API_BASE_URL: "http://127.0.0.1:8765" },
    },
  ],
});
