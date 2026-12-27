// Playwright config for the task 2/5 H5 E2E tests.
// webServer starts the mock API (fresh temp SQLite DB) + vite preview;
// baseURL is the H5. Run:  npx playwright test   (from web/)
import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 120000,
  retries: 0,
  workers: 1, // sequential: tests share one mock API DB
  use: {
    baseURL: 'http://127.0.0.1:4173',
    trace: 'retain-on-failure',
  },
  webServer: {
    command: 'bash e2e-servers.sh',
    url: 'http://127.0.0.1:4173',
    reuseExistingServer: true,
    timeout: 60000,
  },
})
