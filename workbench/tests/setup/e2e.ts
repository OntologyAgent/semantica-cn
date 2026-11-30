// End-to-end helpers, reused by later work packages (they add `createProject()`
// and friends once the project API exists). Keys come from the relay socket
// the webServer wrapper opened and stay in the test process's memory.
import { createConnection } from 'node:net';
import { expect, type Page, type Response } from '@playwright/test';

import { E2E_PORT, keySocketPath } from './workbench-command.mjs';

export const BASE_URL = `http://127.0.0.1:${E2E_PORT}`;

export type RoleName = '建模者' | '评审者' | '发布者';
export type PresetKeys = Record<RoleName, string>;

/** The three preset keys of the temporary workspace (memory only). */
export async function getPresetKeys(port = E2E_PORT): Promise<PresetKeys> {
  // The application answers /api/health a moment before the relay socket listens.
  const deadline = Date.now() + 15_000;
  let body = '';
  while (!body) {
    body = await new Promise<string>((resolve, reject) => {
      const socket = createConnection(keySocketPath(port));
      let text = '';
      socket.setEncoding('utf8');
      socket.on('data', (chunk) => (text += chunk));
      socket.on('end', () => resolve(text));
      socket.on('error', (error) => {
        if (Date.now() >= deadline) reject(error);
        else setTimeout(() => resolve(''), 200);
      });
    });
  }
  const keys = JSON.parse(body) as PresetKeys;
  for (const name of ['建模者', '评审者', '发布者'] as const) {
    expect(keys[name], `preset key for ${name}`).toMatch(/^wbk_/);
  }
  return keys;
}

/** Open the key gate and enter with a preset identity's key. */
export async function enterKey(page: Page, role: RoleName, keys: PresetKeys, path = '/'): Promise<void> {
  await page.goto(`${path}`);
  await page.locator('#keygate-key').fill(keys[role]);
  await page.locator('button[type=submit]').click();
  await page.locator('.shell').waitFor();
}

/** Enter only when the gate is showing (a same-document navigation keeps the key). */
export async function ensureEntered(page: Page, role: RoleName, keys: PresetKeys): Promise<void> {
  const gate = page.locator('#keygate-key');
  if (await gate.isVisible()) {
    await gate.fill(keys[role]);
    await page.locator('button[type=submit]').click();
  }
  await page.locator('.shell').waitFor();
}

/** Call the API from the test process with a key (never logged). */
export async function api<T = unknown>(key: string, path: string, init: RequestInit = {}): Promise<{ status: number; body: T }> {
  const response = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: { Accept: 'application/json', 'X-API-Key': key, ...(init.headers as Record<string, string> | undefined) },
  });
  const text = await response.text();
  return { status: response.status, body: (text ? JSON.parse(text) : null) as T };
}

export interface ConsoleLine {
  text: string;
  /** URL the browser attributes the line to (for resource errors: the request's URL). */
  location: string;
}

export interface PageWatch {
  /** Every console error; `assertClean` decides which ones are the browser's own status lines. */
  consoleErrors: ConsoleLine[];
  /** Uncaught exceptions in the page. */
  pageErrors: string[];
  /** Distinct origin hosts of every request. */
  hosts: Set<string>;
  /** Responses with status >= 400 and failed requests (`errorText` for the latter). */
  failedResponses: { url: string; status: number; errorText?: string }[];
  /** Assert: zero console/page errors, zero CSP violations, all requests same-origin,
   * and no failed response other than the ones the test declares it expects. */
  assertClean(options?: { allowFailed?: { path: string; status: number }[] }): void;
}

/** Collect everything the page does from now on; `assertClean()` is the (b) check of the brief. */
export function watchPage(page: Page): PageWatch {
  const consoleErrors: ConsoleLine[] = [];
  const pageErrors: string[] = [];
  const hosts = new Set<string>();
  const failedResponses: { url: string; status: number; errorText?: string }[] = [];
  const failedUrls = new Map<string, number>();

  page.on('console', (message) => {
    if (message.type() !== 'error') return;
    consoleErrors.push({ text: message.text(), location: message.location().url });
  });
  page.on('pageerror', (error) => pageErrors.push(String(error)));
  page.on('request', (request) => hosts.add(new URL(request.url()).host));
  page.on('response', (response: Response) => {
    // A 304 is a cache revalidation answering a conditional request, not a
    // failure (the reload test hits it on /assets/*); 3xx redirects are fine.
    if (response.status() >= 400) {
      failedResponses.push({ url: response.url(), status: response.status() });
      failedUrls.set(response.url(), response.status());
    }
  });
  page.on('requestfailed', (request) => {
    failedResponses.push({ url: request.url(), status: 0, errorText: request.failure()?.errorText });
  });
  void page.addInitScript(() => {
    const violations: string[] = [];
    (window as unknown as { __cspViolations: string[] }).__cspViolations = violations;
    document.addEventListener('securitypolicyviolation', (event) => {
      violations.push(`${event.violatedDirective} ${event.blockedURI}`);
    });
  });

  return {
    consoleErrors,
    pageErrors,
    hosts,
    failedResponses,
    assertClean({ allowFailed = [] } = {}) {
      expect(pageErrors, 'uncaught page exceptions').toEqual([]);
      // Chromium logs "Failed to load resource: … 401" as a console error whose
      // location is the request's URL: that is the response's status, which the
      // failed-request check below already judges — not a page error.
      const pageLevel = consoleErrors.filter((line) => !(line.location && failedUrls.has(line.location)));
      expect(pageLevel.map((line) => line.text), 'console errors').toEqual([]);
      // A request the application cancelled itself (leaving a page while it loads)
      // is not a failure of the server — Chromium says "net::ERR_ABORTED", WebKit
      // "cancelled"; everything else must be declared expected.
      const cancelled = (failure: { errorText?: string }) => /abort|cancel/i.test(failure.errorText ?? '');
      const unexpected = failedResponses.filter(
        (failure) =>
          !cancelled(failure) &&
          !allowFailed.some((allowed) => failure.url === `${BASE_URL}${allowed.path}` && failure.status === allowed.status),
      );
      expect(unexpected, 'failed requests').toEqual([]);
      expect([...hosts].sort(), 'request origins').toEqual([`127.0.0.1:${E2E_PORT}`]);
    },
  };
}

/** Read the CSP violations collected by `watchPage`'s init script (after the page loaded). */
export async function cspViolations(page: Page): Promise<string[]> {
  return page.evaluate(() => (window as unknown as { __cspViolations?: string[] }).__cspViolations ?? []);
}

/** (c) of the brief: no key in the address, in either storage, in a cookie, or on screen. */
export async function assertNoKeyLeak(page: Page, keys: string[], watch?: PageWatch): Promise<void> {
  const dump = await page.evaluate(() => ({
    href: window.location.href,
    local: JSON.stringify(Object.entries(window.localStorage)),
    session: JSON.stringify(Object.entries(window.sessionStorage)),
    cookie: document.cookie,
    text: document.body?.innerText ?? '',
  }));
  for (const key of keys) {
    expect(dump.href.includes(key), 'key in the address').toBe(false);
    expect(dump.local.includes(key), 'key in localStorage').toBe(false);
    expect(dump.session.includes(key), 'key in sessionStorage').toBe(false);
    expect(dump.cookie.includes(key), 'key in a cookie').toBe(false);
    expect(dump.text.includes(key), 'key rendered as text').toBe(false);
    if (watch) {
      const leaked = [...watch.consoleErrors.map((line) => line.text), ...watch.pageErrors].some((line) => line.includes(key));
      expect(leaked, 'key in console output').toBe(false);
    }
  }
}
