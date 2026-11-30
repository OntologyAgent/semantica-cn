import assert from 'node:assert/strict';
import { test } from 'node:test';
import { act, cleanup, fireEvent, render, renderHook, screen } from '@testing-library/react';

import { Link, matchRoute, navigate, readLocation, routes, useLocation } from '../../src/router';
import { i18n } from '../setup/i18n';

test.afterEach(cleanup);

test('router: every registered path matches itself, trailing slashes and all; unknown paths are null', () => {
  for (const route of routes) {
    assert.equal(matchRoute(route.path)?.path, route.path);
    if (route.path !== '/') assert.equal(matchRoute(`${route.path}/`)?.path, route.path);
  }
  assert.equal(matchRoute('/nowhere'), null);
  assert.equal(matchRoute('/projects/unknown'), null);
  assert.equal(matchRoute(''), matchRoute('/'));
});

test('router: the landing page is delivered and the other destinations say so in both languages', async () => {
  assert.equal(routes[0].path, '/');
  assert.equal(routes[0].delivered, true);
  for (const language of ['en', 'zh'] as const) {
    await i18n.changeLanguage(language);
    for (const route of routes) {
      const label = i18n.t(route.labelKey);
      assert.ok(label && label !== route.labelKey, `${route.labelKey} resolves in ${language}`);
      if (!route.delivered) {
        assert.equal(route.component, undefined);
      }
    }
  }
  await i18n.changeLanguage('en');
});

test('router: the hash carries the state and the dev switch; nothing else is read from it', () => {
  window.history.replaceState(null, '', '/#state=error');
  assert.deepEqual(readLocation(), { pathname: '/', hash: 'state=error', state: 'error' });
  window.history.replaceState(null, '', '/projects#dev');
  assert.deepEqual(readLocation(), { pathname: '/projects', hash: 'dev', state: null });
  window.history.replaceState(null, '', '/quality');
  assert.deepEqual(readLocation(), { pathname: '/quality', hash: '', state: null });
});

test('router: navigate changes the address and the hook follows', () => {
  const { result } = renderHook(() => useLocation());
  assert.equal(result.current.pathname, '/quality');
  act(() => navigate('/projects', 'loading'));
  assert.equal(result.current.pathname, '/projects');
  assert.equal(result.current.state, 'loading');
  assert.equal(window.location.hash, '#state=loading');
  act(() => navigate('/', null));
  assert.equal(result.current.pathname, '/');
  assert.equal(result.current.state, null);
  assert.equal(window.location.hash, '');
});

test('router: Link renders a real href, navigates in-app on click and then runs `after`', () => {
  let after = 0;
  render(
    <>
      <Link to="/quality" state="offline">
        Quality
      </Link>
      <Link to="/" after={() => (after += 1)}>
        Home
      </Link>
    </>,
  );
  const quality = screen.getByRole('link', { name: 'Quality' });
  assert.equal(quality.getAttribute('href'), '/quality#state=offline');
  fireEvent.click(quality);
  assert.equal(window.location.pathname, '/quality');
  assert.equal(window.location.hash, '#state=offline');
  assert.equal(after, 0);

  const home = screen.getByRole('link', { name: 'Home' });
  assert.equal(home.getAttribute('href'), '/');
  fireEvent.click(home);
  assert.equal(window.location.pathname, '/');
  assert.equal(after, 1);
});

test('router: Link exposes the accessible name and the current page for icon-only links', () => {
  render(
    <Link to="/projects" label="Projects" current>
      <svg aria-hidden="true" />
    </Link>,
  );
  const link = screen.getByRole('link', { name: 'Projects' });
  assert.equal(link.getAttribute('aria-current'), 'page');
});
