// (a)–(i) of the WP04 brief, against the built bundle + the real application
// + a temporary workspace. Every test repeats (b) and (c) afterwards.
import { expect, test } from '@playwright/test';

import {
  api,
  assertNoKeyLeak,
  cspViolations,
  ensureEntered,
  enterKey,
  getPresetKeys,
  watchPage,
  type PageWatch,
  type PresetKeys,
} from '../tests/setup/e2e';

test.describe.configure({ mode: 'serial' });

const RAW_KEY_NAME = /\b(?:nav|shell|identity|state|common)\.[A-Za-z]+/;
const DESTINATIONS: { path: string; label: string; delivered: boolean }[] = [
  { path: '/', label: '概览', delivered: true },
  { path: '/projects', label: '项目', delivered: false },
  { path: '/ontology', label: '本体', delivered: false },
  { path: '/quality', label: '质量', delivered: false },
  { path: '/versions', label: '版本', delivered: false },
  { path: '/console', label: '任务台', delivered: false },
  { path: '/governance', label: '治理', delivered: false },
];

let keys: PresetKeys;
let watch: PageWatch;
const allKeys = () => Object.values(keys);

test.beforeAll(async () => {
  keys = await getPresetKeys();
});

test.beforeEach(async ({ page }) => {
  watch = watchPage(page);
});

test.afterEach(async ({ page }, testInfo) => {
  const failed: { path: string; status: number }[] = [];
  // The deliberate 401 of the invalid-key test is the only allowed failed request.
  if (testInfo.title.includes('invalid key')) failed.push({ path: '/api/identity', status: 401 });
  await assertNoKeyLeak(page, allKeys(), watch);
  // The real CSP check: `securitypolicyviolation` events collected in the page.
  expect(await cspViolations(page), 'content security policy violations').toEqual([]);
  watch.assertClean({ allowFailed: failed });
});

test('(a) pasting the modeler key opens the shell with the identity 建模者', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('h1')).toHaveText('输入密钥');
  await expect(page.locator('#keygate-key')).toHaveAttribute('type', 'password');
  await page.locator('#keygate-key').fill(keys['建模者']);
  await page.locator('button[type=submit]').click();
  await expect(page.locator('.shell')).toBeVisible();
  await expect(page.locator('h1')).toHaveCount(1);
  await expect(page.locator('h1')).toHaveText('概览');
  await expect(page.locator('html')).toHaveAttribute('lang', 'zh-CN');
  const identity = page.locator('.identity');
  await expect(identity).toContainText('建模者');
  await expect(identity).toContainText('modeler');
  await expect(identity).toContainText('本地');
  // The capabilities come from /api/health; each says 可用 or 不可用.
  const capabilities = page.getByRole('table', { name: '服务端能力' });
  await expect(capabilities).toBeVisible();
  await expect(capabilities.locator('tbody tr')).toHaveCount(5);
  await expect(capabilities.locator('tbody tr').first()).toContainText(/可用|不可用/);
  const health = await api<{ capabilities: { serialization: boolean; shacl: boolean } }>(keys['建模者'], '/api/health');
  expect(health.status).toBe(200);
  await expect(capabilities.locator('tbody tr').nth(0)).toContainText(health.body.capabilities.serialization ? '可用' : '不可用');
  await expect(capabilities.locator('tbody tr').nth(1)).toContainText(health.body.capabilities.shacl ? '可用' : '不可用');
});

test('(d) an invalid key says 密钥无效, keeps the input, and stays at the gate', async ({ page }) => {
  const bogus = `wbk_${'x'.repeat(26)}_${'y'.repeat(43)}`;
  await page.goto('/');
  await page.locator('#keygate-key').fill(bogus);
  await page.locator('button[type=submit]').click();
  await expect(page.getByRole('alert')).toContainText('密钥无效');
  await expect(page.locator('#keygate-key')).toHaveValue(bogus);
  await expect(page.locator('#keygate-key')).toHaveAttribute('aria-invalid', 'true');
  await expect(page.locator('.keygate')).toBeVisible();
  await expect(page.locator('.shell')).toHaveCount(0);
  expect(page.url()).not.toContain(bogus);
  await assertNoKeyLeak(page, [bogus]);
});

test('(e) another key is another identity: the reviewer key shows 评审者 / reviewer', async ({ page }) => {
  await enterKey(page, '建模者', keys);
  await expect(page.locator('.identity')).toContainText('建模者');
  await page.getByRole('button', { name: '换一把密钥' }).click();
  await expect(page.locator('h1')).toHaveText('输入密钥');
  await page.locator('#keygate-key').fill(keys['评审者']);
  await page.locator('button[type=submit]').click();
  await expect(page.locator('.shell')).toBeVisible();
  const identity = page.locator('.identity');
  await expect(identity).toContainText('评审者');
  await expect(identity).toContainText('reviewer');
  await expect(identity).not.toContainText('modeler');
  // Both identities were verified in this session, so switching back needs no key.
  await page.getByRole('button', { name: '切换到 建模者' }).click();
  await expect(page.locator('.identity')).toContainText('modeler');
  await assertNoKeyLeak(page, allKeys());
});

test('(f) switching language changes the copy and <html lang>, and never shows a raw key name', async ({ page }) => {
  await enterKey(page, '建模者', keys);
  await page.getByRole('button', { name: '语言: English' }).click();
  await expect(page.locator('h1')).toHaveText('Overview');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.locator('nav[aria-label="Navigation"]')).toBeVisible();
  expect(await page.locator('body').innerText()).not.toMatch(RAW_KEY_NAME);
  await page.getByRole('button', { name: 'Language: 中文' }).click();
  await expect(page.locator('h1')).toHaveText('概览');
  await expect(page.locator('html')).toHaveAttribute('lang', 'zh-CN');
  await expect(page.locator('nav[aria-label="导航"]')).toBeVisible();
  expect(await page.locator('body').innerText()).not.toMatch(RAW_KEY_NAME);
});

test('every sidebar destination switches the content and the address; undelivered ones say so', async ({ page }) => {
  await enterKey(page, '建模者', keys);
  for (const destination of DESTINATIONS) {
    const item = page.locator('.sidebar__list').getByRole('link', { name: new RegExp(destination.label) });
    await item.click();
    await expect(page).toHaveURL(new RegExp(`${destination.path === '/' ? '/$' : `${destination.path}$`}`));
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.locator('h1')).toHaveText(destination.label);
    await expect(item).toHaveAttribute('aria-current', 'page');
    // Selected = neutral grey pill: grey background, no bar on either side.
    const style = await item.evaluate((element) => {
      const computed = getComputedStyle(element);
      const [r, g, b] = computed.backgroundColor.match(/\d+/g)?.map(Number) ?? [];
      return { r, g, b, left: computed.borderLeftWidth, right: computed.borderRightWidth };
    });
    expect(style.r).toBe(style.g);
    expect(style.g).toBe(style.b);
    expect(style.left).toBe('0px');
    expect(style.right).toBe('0px');
    if (destination.delivered) {
      await expect(page.getByRole('table', { name: '服务端能力' })).toBeVisible();
    } else {
      await expect(page.locator('main')).toContainText('此模块尚未交付');
      await expect(page.locator('main table')).toHaveCount(0);
      await expect(page.locator('.sidebar__list').getByRole('link', { name: new RegExp(destination.label) })).toContainText('未交付');
    }
  }
});

test('(g) the bar folds to icons and unfolds; at 768 and 375 there is no horizontal scroll and navigation stays reachable', async ({ page }) => {
  await enterKey(page, '建模者', keys);
  // Wide: expanded by default (icon + name); the button folds it to icons and back.
  await expect(page.locator('#sidebar')).not.toHaveClass(/sidebar--folded/);
  await expect(page.locator('#sidebar .sidebar__label').first()).toBeVisible();
  await page.getByRole('button', { name: '收起导航' }).click();
  await expect(page.locator('#sidebar')).toHaveClass(/sidebar--folded/);
  await expect(page.locator('#sidebar .sidebar__label').first()).toBeHidden();
  await expect(page.locator('#sidebar').getByRole('link', { name: '项目', exact: true })).toBeVisible(); // folded: explicit name
  await page.getByRole('button', { name: '展开导航' }).click();
  await expect(page.locator('#sidebar .sidebar__label').first()).toBeVisible();
  for (const width of [768, 375]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(page.locator('.sidebar--folded')).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, `horizontal overflow at ${width}`).toBeLessThanOrEqual(0);
    // The title is fully inside the viewport.
    const title = await page.locator('h1').boundingBox();
    expect(title).not.toBeNull();
    expect(title!.x).toBeGreaterThanOrEqual(0);
    expect(title!.x + title!.width).toBeLessThanOrEqual(width);
    // Every module is reachable by name from the folded bar, without opening anything.
    for (const destination of DESTINATIONS) {
      await expect(page.locator('#sidebar').getByRole('link', { name: destination.label, exact: true })).toBeVisible();
    }
    // The menu opens the labelled list as a drawer; choosing a page closes it.
    await page.getByRole('button', { name: '展开导航' }).click();
    await expect(page.locator('.sidebar--drawer')).toBeVisible();
    await expect(page.locator('.sidebar--drawer .sidebar__item')).toHaveCount(DESTINATIONS.length);
    await page.locator('.sidebar--drawer').getByRole('link', { name: /^项目/ }).click();
    await expect(page.locator('.sidebar--drawer')).toHaveCount(0);
    await expect(page.locator('h1')).toHaveText('项目');
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    await page.locator('#sidebar').getByRole('link', { name: '概览', exact: true }).click();
    await expect(page.locator('h1')).toHaveText('概览');
  }
});

test('(h) a reload returns to the key gate and nothing of the key was stored', async ({ page }) => {
  await enterKey(page, '建模者', keys);
  await page.reload();
  await expect(page.locator('h1')).toHaveText('输入密钥');
  await expect(page.locator('.shell')).toHaveCount(0);
  const stored = await page.evaluate(() => ({
    local: Object.keys(window.localStorage).sort(),
    session: Object.keys(window.sessionStorage).sort(),
  }));
  expect(stored.local.every((name) => name === 'semantica.workbench.lang'), stored.local.join()).toBe(true);
  expect(stored.session).toEqual([]);
});

test('(i) an unknown address is the not-found state, never a blank page', async ({ page }) => {
  await page.goto('/nowhere');
  // A typed address is a fresh load: the gate first, then the same page comes back.
  await ensureEntered(page, '建模者', keys);
  await expect(page.locator('h1')).toHaveText('找不到页面');
  await expect(page.locator('main')).toContainText('/nowhere');
  await page.getByRole('link', { name: '回到概览' }).click();
  await expect(page.locator('h1')).toHaveText('概览');
});

test('states are reachable by address and render their copy', async ({ page }) => {
  await enterKey(page, '建模者', keys);
  const cases: [string, string][] = [
    ['error', '出错了'],
    ['offline', '离线'],
    ['forbidden', '没有权限'],
    ['empty', '还没有内容'],
    ['not-delivered', '此模块尚未交付'],
  ];
  for (const [state, copy] of cases) {
    await page.goto(`/#state=${state}`);
    // The first goto is a full load (the key is gone); the next ones change only
    // the hash and keep the page — ensureEntered handles both.
    await ensureEntered(page, '建模者', keys);
    await expect(page.locator('h1')).toHaveText('概览');
    await expect(page.locator('main')).toContainText(copy);
  }
});

test('(b) the whole tour makes requests to one origin only and logs nothing', async ({ page }) => {
  await enterKey(page, '评审者', keys);
  for (const destination of DESTINATIONS) {
    await page.locator('#sidebar').getByRole('link', { name: new RegExp(`^${destination.label}`) }).click();
    await expect(page.locator('h1')).toHaveText(destination.label);
  }
  await page.getByRole('button', { name: '语言: English' }).click();
  await expect(page.locator('h1')).toHaveText('Governance');
  await page.reload();
  await expect(page.locator('h1')).toHaveText('Enter your key');
  expect(watch.consoleErrors).toEqual([]);
  expect(watch.pageErrors).toEqual([]);
  expect([...watch.hosts]).toEqual(['127.0.0.1:8795']);
});
