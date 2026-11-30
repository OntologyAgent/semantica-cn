// One review session for the scripts: the REAL application on a temporary
// workspace plus a browser page that is already past the key gate. Everything
// the scripts share (entering, navigating to a state, collecting errors).
import { chromium, firefox, webkit } from '@playwright/test';

import { launchWorkbench } from '../../tests/setup/e2e-server.mjs';

export const SCRIPT_PORT = 8796; // e2e uses 8795; the two never collide

export async function openSession({ port = SCRIPT_PORT, browserName = 'chromium', locale = 'zh-CN', role = '建模者' } = {}) {
  const server = await launchWorkbench({ port });
  await server.ready;
  const launcher = { chromium, firefox, webkit }[browserName] ?? chromium;
  const browser = await launcher.launch();
  const context = await browser.newContext({ locale, viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', (error) => errors.push(String(error)));

  /** Get past the key gate if it is showing (a full load forgets the key; a hash change does not). */
  async function enterIfGate() {
    const gate = page.locator('#keygate-key');
    if (await gate.isVisible()) {
      await gate.fill(server.keys[role]);
      await page.locator('button[type=submit]').click();
    }
    await page.locator('.shell').waitFor();
    await page.waitForLoadState('networkidle');
  }

  /** Go to `path` (optionally with `#state=`) and make sure the shell is showing. */
  async function goto(path, state = null) {
    await page.goto(`${server.baseUrl}${path}${state ? `#state=${state}` : ''}`);
    await enterIfGate();
  }

  async function close() {
    await browser.close();
    await server.stop();
  }

  return { baseUrl: server.baseUrl, keys: server.keys, page, context, browser, goto, enterIfGate, errors, close };
}
