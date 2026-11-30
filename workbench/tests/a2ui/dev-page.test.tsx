// T028 step 4: the dev page on its three outcomes. The catalog fetch is
// stubbed (fetch stub from WP04's test setup); the card goes through the real
// processor factory and host. The page renders in Chinese, as in the demo.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';

import { useLanguage } from '../setup/i18n';
import { errorAnswer, installFetchStub, type FetchStub } from '../setup/fetch-stub';
import DevPage from '../../src/dev/DevPage';
import { builtInCatalog } from '../../src/features/a2ui/catalog';
import { registry } from '../../src/features/a2ui/registry';
import { rememberIdentity } from '../../src/security/keys';
import { goldenHash } from './helpers';

const REMOTE = { catalogId: builtInCatalog.catalogId, protocolVersion: '1.0', sha256: goldenHash() };

test.beforeEach(async () => {
  // The page's requests carry the active key (WP04's client).
  rememberIdentity({ id: '01DEV', display_name: '调试', roles: ['modeler'], assurance: 'local' }, 'wbk_dev_page_key');
  await useLanguage('zh');
});

test.afterEach(async () => {
  cleanup();
  await useLanguage('en');
});

function stubCatalog(answer: unknown): FetchStub {
  const stub = installFetchStub();
  stub.handler = (() => answer) as NonNullable<FetchStub['handler']>;
  return stub;
}

async function mount() {
  const view = render(<DevPage forcedState={null} />);
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 80));
  });
  return view;
}

async function settle() {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 30));
  });
}

test('a2ui dev page: matching hashes render the card with every component annotated and zero errors', async () => {
  stubCatalog({ status: 200, body: REMOTE });
  const view = await mount();
  await waitFor(() => assert.ok(view.container.querySelector('[data-a2ui-component="Card"]')));
  assert.match(view.container.textContent ?? '', /目录一致/);
  const components = [...view.container.querySelectorAll('[data-a2ui-component]')].map((element) => element.getAttribute('data-a2ui-component'));
  for (const name of ['Card', 'Column', 'Text', 'Divider']) assert.ok(components.includes(name), name);
  assert.equal(view.container.querySelector('[data-a2ui-unknown]'), null);
  const errors = view.container.querySelector('[data-m="errors"]');
  assert.equal(errors?.getAttribute('data-errors'), '0');
  assert.match(errors?.textContent ?? '', /处理器错误 0/);
  assert.match(errors?.textContent ?? '', /界面区域错误 0/);
  assert.match(view.container.textContent ?? '', /示例数据 · 手写卡片/);
  assert.equal(screen.getAllByRole('heading', { level: 1 }).length, 1);
  assert.equal(screen.getByRole('heading', { level: 1 }).textContent, '调试入口');
});

test('a2ui dev page: the markdown sample shows raw HTML as text, an image as alt text, links with copy', async () => {
  stubCatalog({ status: 200, body: REMOTE });
  const view = await mount();
  const markdown = view.container.querySelector('[data-m="markdown"]') as HTMLElement;
  assert.equal(markdown.querySelector('script'), null);
  assert.equal(markdown.querySelector('b'), null);
  assert.equal(markdown.querySelector('img'), null);
  assert.equal(markdown.querySelector('a'), null);
  assert.match(markdown.textContent ?? '', /<script>alert\("x"\)<\/script>/);
  assert.match(markdown.textContent ?? '', /示例图片/);
  assert.equal(markdown.querySelectorAll('button[data-a2ui-copy]').length, 2);
});

test('a2ui dev page: flipping one digit of the local hash refuses to render and names both hashes; restore brings the card back', async () => {
  stubCatalog({ status: 200, body: REMOTE });
  const view = await mount();
  await waitFor(() => assert.ok(view.container.querySelector('[data-a2ui-component="Card"]')));
  fireEvent.click(screen.getByRole('button', { name: '把本地哈希改掉一位再比对' }));
  await settle();
  assert.equal(view.container.querySelector('[data-a2ui-component]'), null, 'no card while the hashes differ');
  const refusal = view.container.querySelector('[data-m="refusal"]');
  assert.equal(refusal?.getAttribute('role'), 'alert');
  assert.match(refusal?.textContent ?? '', /目录哈希不一致/);
  const flipped = builtInCatalog.sha256[0] === '0' ? '1' : '0';
  assert.equal(view.container.querySelector('[data-m="local-hash"]')?.textContent, flipped + builtInCatalog.sha256.slice(1));
  assert.equal(view.container.querySelector('[data-m="server-hash"]')?.textContent, builtInCatalog.sha256);
  assert.equal(view.container.querySelector('[data-m="verdict"]')?.getAttribute('data-verdict'), 'mismatch');
  assert.match(view.container.querySelector('[data-m="card-empty"]')?.textContent ?? '', /未渲染/);
  fireEvent.click(screen.getByRole('button', { name: '恢复' }));
  await settle();
  assert.ok(view.container.querySelector('[data-a2ui-component="Card"]'), 'the card is back');
  assert.equal(view.container.querySelector('[data-m="verdict"]')?.getAttribute('data-verdict'), 'same');
});

test('a2ui dev page: a missing implementation is an error on the page, not a blank', async () => {
  // The real seam: the registry object. Drop one implemented function from it
  // (what deleting its line in registry.json does) and the contract check throws.
  const removed = registry.functions.splice(registry.functions.indexOf('copyText'), 1);
  try {
    stubCatalog({ status: 200, body: REMOTE });
    const view = await mount();
    const refusal = view.container.querySelector('[data-m="refusal"]');
    assert.equal(refusal?.getAttribute('role'), 'alert');
    assert.match(refusal?.textContent ?? '', /目录组件缺少实现：copyText/);
    assert.equal(view.container.querySelector('[data-a2ui-component]'), null, 'no card while the contract fails');
    assert.match(view.container.querySelector('[data-m="card-empty"]')?.textContent ?? '', /未渲染/);
  } finally {
    registry.functions.push(...removed);
  }
});

test('a2ui dev page: the catalog endpoint failing is the shell\'s error state, with a retry', async () => {
  const stub = stubCatalog(errorAnswer(500, 'INTERNAL_ERROR', 'boom'));
  const view = await mount();
  assert.match(view.container.querySelector('[role="alert"]')?.textContent ?? '', /出错了/);
  assert.equal(view.container.querySelector('[data-a2ui-component]'), null);
  stub.handler = () => ({ status: 200, body: REMOTE });
  fireEvent.click(screen.getByRole('button', { name: '重试' }));
  await waitFor(() => assert.ok(view.container.querySelector('[data-a2ui-component="Card"]')));
});

test('a2ui dev page: the catalog endpoint is reached with the key, as WP04\'s client does', async () => {
  const stub = stubCatalog({ status: 200, body: REMOTE });
  await mount();
  const call = stub.calls.find((c) => c.path === '/api/a2ui/catalog');
  assert.ok(call);
  assert.equal(call.headers['x-api-key'], 'wbk_dev_page_key');
});

test('a2ui dev page (review R3): the Markdown sample\'s copy buttons copy and mark themselves', async () => {
  const copied: string[] = [];
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: { writeText: async (text: string) => void copied.push(text) },
  });
  stubCatalog({ status: 200, body: REMOTE });
  const view = await mount();
  const buttons = [...view.container.querySelectorAll<HTMLButtonElement>('[data-m="markdown"] button[data-a2ui-copy]')];
  assert.equal(buttons.length, 2);
  fireEvent.click(buttons[0]);
  await settle();
  assert.deepEqual(copied, ['https://example.invalid/spec']);
  assert.equal(buttons[0].getAttribute('data-a2ui-copied'), 'true');
  assert.equal(buttons[1].getAttribute('data-a2ui-copied'), null);
});

test('a2ui dev page (review R3): a failed copy does not mark the button', async () => {
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: { writeText: async () => Promise.reject(new Error('denied')) },
  });
  stubCatalog({ status: 200, body: REMOTE });
  const view = await mount();
  const button = view.container.querySelector<HTMLButtonElement>('[data-m="markdown"] button[data-a2ui-copy]');
  assert.ok(button);
  fireEvent.click(button);
  await settle();
  assert.equal(button.getAttribute('data-a2ui-copied'), null);
});
