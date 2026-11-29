// End-to-end: the built bundle served by the REAL application, started on a
// temporary workspace — never the Vite dev server, never a stubbed API.
// `webServer` runs tests/setup/e2e-server.mjs, which launches
// `semantica-workbench --host 127.0.0.1 --port 8795 --no-browser --workspace <tmp>`
// and relays the one-time printed keys to the tests over an owner-only socket.
import { defineConfig } from '@playwright/test';

import { E2E_PORT } from './tests/setup/workbench-command.mjs';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [['list']],
  use: {
    baseURL: `http://127.0.0.1:${E2E_PORT}`,
    locale: 'zh-CN',
    viewport: { width: 1440, height: 900 },
    // No traces, videos or screenshots: nothing that could carry a key into a report file.
    trace: 'off',
    video: 'off',
    screenshot: 'off',
  },
  projects: [
    { name: 'chromium', use: { browserName: 'chromium' } },
    { name: 'firefox', use: { browserName: 'firefox' } },
    { name: 'webkit', use: { browserName: 'webkit' } },
  ],
  webServer: {
    command: 'node tests/setup/e2e-server.mjs',
    url: `http://127.0.0.1:${E2E_PORT}/api/health`,
    reuseExistingServer: false,
    stdout: 'pipe',
    stderr: 'pipe',
    timeout: 90_000,
    // SIGTERM lets the wrapper stop the application and delete the temporary
    // workspace; a hard kill would leave the directory behind.
    gracefulShutdown: { signal: 'SIGTERM', timeout: 10_000 },
  },
});
