import assert from 'node:assert/strict';
import { mock, test } from 'node:test';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';

import { ErrorBoundary } from '../../src/shell/ErrorBoundary';
import { PageFrame } from '../../src/shell/PageFrame';
import { Empty, ErrorState, Forbidden, Loading, NotDelivered, Offline, Partial } from '../../src/shell/states';
import { useLanguage } from '../setup/i18n';

/** Switch language inside act(): mounted components re-render on the change. */
async function setLanguage(language: 'en' | 'zh'): Promise<void> {
  await act(async () => {
    await useLanguage(language);
  });
}

test.afterEach(() => {
  cleanup();
  mock.timers.reset();
});

test('states: Loading shows nothing for 300ms, a light line until 2s, then bars, and says so after 10s', async () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  const view = render(<Loading rows={3} />);
  const status = () => view.container.querySelector('[role="status"]');
  assert.equal(status(), null, 'nothing is indicated under 300ms');

  await act(async () => mock.timers.tick(300));
  assert.ok(status()?.classList.contains('state--loading-light'));
  assert.match(status()?.textContent ?? '', /Loading/);
  assert.equal(view.container.querySelectorAll('.state__bar').length, 0, 'no bars yet');

  await act(async () => mock.timers.tick(1700));
  assert.ok(status()?.classList.contains('state--loading-skeleton'));
  assert.equal(view.container.querySelectorAll('.state__bar').length, 3);
  assert.match(status()?.textContent ?? '', /Loading/);

  await act(async () => mock.timers.tick(8000));
  assert.ok(status()?.classList.contains('state--loading-slow'));
  assert.match(status()?.textContent ?? '', /Still loading/);
  // No spinner anywhere: the ladder is line → bars → words.
  assert.equal(view.container.querySelectorAll('[class*="spin"], [class*="spinner"]').length, 0);
});

test('states: Loading unmounts cleanly (its timers are cleared with it)', async () => {
  mock.timers.enable({ apis: ['setTimeout'] });
  const view = render(<Loading />);
  view.unmount();
  // Ticking past every threshold must not touch the unmounted component.
  await act(async () => mock.timers.tick(12000));
  assert.equal(view.container.querySelector('[role="status"]'), null);
});

test('states: the three empty states have their own copy, in both languages', async () => {
  await setLanguage('en');
  const first = render(<Empty kind="first" />).container.textContent ?? '';
  assert.match(first, /Nothing here yet/);
  cleanup();
  const filtered = render(<Empty kind="no-results" />).container.textContent ?? '';
  assert.match(filtered, /No matching results/);
  cleanup();
  const cleared = render(<Empty kind="cleared" />).container.textContent ?? '';
  assert.match(cleared, /Cleared/);

  await setLanguage('zh');
  cleanup();
  const zh = render(<Empty kind="first" />).container.textContent ?? '';
  assert.match(zh, /还没有内容/);
});

test('states: ErrorState answers the three questions, shows the code and the last good time or never', async () => {
  await setLanguage('en');
  let retried = 0;
  const view = render(
    <ErrorState
      what="GET /api/health → 500 INTERNAL_ERROR"
      why="The policy file could not be read"
      next="Retry"
      code="INTERNAL_ERROR"
      onRetry={() => (retried += 1)}
    />,
  );
  const alert = screen.getByRole('alert');
  assert.match(alert.textContent ?? '', /Something went wrong/);
  assert.match(alert.textContent ?? '', /What happened/);
  assert.match(alert.textContent ?? '', /GET \/api\/health → 500 INTERNAL_ERROR/);
  assert.match(alert.textContent ?? '', /Why/);
  assert.match(alert.textContent ?? '', /What you can do/);
  assert.match(alert.textContent ?? '', /INTERNAL_ERROR/);
  assert.match(view.container.querySelector('[data-m="error-last-ok"]')?.textContent ?? '', /never/);
  fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
  assert.equal(retried, 1);
  cleanup();

  render(<ErrorState what="x" lastOk="2026-11-30T01:02:03Z" />);
  assert.doesNotMatch(screen.getByRole('alert').textContent ?? '', /never/);
  assert.match(screen.getByRole('alert').textContent ?? '', /2026/);
  assert.equal(screen.queryByRole('button'), null, 'no retry button without a handler');
});

test('states: Forbidden is its own state with a way out, and the host case is a deployment message', async () => {
  await setLanguage('en');
  const role = render(<Forbidden />).container.textContent ?? '';
  assert.match(role, /No permission/);
  assert.match(role, /Switch to an identity/);
  assert.doesNotMatch(role, /not found|404/i);
  cleanup();
  const host = render(<Forbidden hostNotAllowed />).container.textContent ?? '';
  assert.match(host, /host or origin is not allowed/);
  assert.match(host, /deployment problem/);
});

test('states: Offline, NotDelivered and Partial say exactly what they are', async () => {
  await setLanguage('en');
  const offline = render(<Offline onRetry={() => undefined} />).container.textContent ?? '';
  assert.match(offline, /Offline/);
  assert.match(offline, /Retry/);
  cleanup();
  const missing = render(<NotDelivered />).container.textContent ?? '';
  assert.match(missing, /This module has not been delivered/);
  assert.doesNotMatch(missing, /\d/, 'no sample numbers in an undelivered module');
  cleanup();
  const partial = render(<Partial>the part that loaded</Partial>).container.textContent ?? '';
  assert.match(partial, /Some content did not load/);
  assert.match(partial, /the part that loaded/);
});

test('states: PageFrame is one noun h1 with its stamp and intro', () => {
  render(
    <PageFrame title="Projects" intro="intro" stamp={<span>Checked just now</span>}>
      <p>body</p>
    </PageFrame>,
  );
  const headings = screen.getAllByRole('heading', { level: 1 });
  assert.equal(headings.length, 1);
  assert.equal(headings[0].textContent, 'Projects');
  assert.match(document.body.textContent ?? '', /intro/);
  assert.match(document.body.textContent ?? '', /Checked just now/);
});

test('states: a render error becomes the fatal state instead of a white page, and shows only the error name', async () => {
  await setLanguage('en');
  const quiet = mock.method(console, 'error', () => undefined);
  function Bomb(): never {
    throw new RangeError('secret detail that must not be shown');
  }
  const view = render(
    <ErrorBoundary>
      <Bomb />
    </ErrorBoundary>,
  );
  const alert = screen.getByRole('alert');
  assert.match(alert.textContent ?? '', /The workbench could not display this page/);
  assert.match(alert.textContent ?? '', /RangeError/);
  assert.doesNotMatch(alert.textContent ?? '', /secret detail/);
  assert.ok(screen.getByRole('button', { name: 'Reload' }));
  assert.ok(view.container.textContent, 'the page is not blank');
  quiet.mock.restore();
});
