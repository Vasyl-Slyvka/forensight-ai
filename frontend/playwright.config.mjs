import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import process from "node:process";

const root = fileURLToPath(new URL("../", import.meta.url));
const python =
  process.platform === "win32"
    ? ".venv\\Scripts\\python.exe"
    : ".venv/bin/python";
const interpreter = existsSync(
  new URL(`../${python.replaceAll("\\", "/")}`, import.meta.url),
)
  ? python
  : "python";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 20_000 },
  workers: 1,
  fullyParallel: false,
  reporter: "list",
  use: {
    baseURL: process.env.FORENSIGHT_E2E_BASE_URL || "http://127.0.0.1:5173",
    browserName: "chromium",
    viewport: { width: 1440, height: 1050 },
    trace: "retain-on-failure",
  },
  webServer: process.env.FORENSIGHT_E2E_BASE_URL
    ? []
    : [
        {
          command: `${interpreter} -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1`,
          cwd: root,
          url: "http://127.0.0.1:8000/api/v1/health",
          reuseExistingServer: !process.env.CI,
          timeout: 60_000,
        },
        {
          command:
            "node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort",
          url: "http://127.0.0.1:5173",
          reuseExistingServer: !process.env.CI,
          timeout: 60_000,
        },
      ],
});
