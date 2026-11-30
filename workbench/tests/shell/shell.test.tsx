// The shell's red conditions (brief T022/T023): no shell without a key, the
// unknown address is a state and not blank, exactly one h1 per screen, the
// document language follows the switch, the selected state carries no colour
// bar that folds to icons — and the key never leaves memory.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { mock, test } from 'node:test';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';

import { App } from '../../src/App';
import { changeLanguage } from '../../src/i18n';
import { navigate, navRoutes, routes } from '../../src/router';
import { ErrorBoundary } from '../../src/shell/ErrorBoundary';
import { getActiveKey, listVerifiedIdentities } from '../../src/security/keys';
import { errorAnswer, healthAnswer, identityAnswer, installFetchStub, type FetchStub } from '../setup/fetch-stub';
import { NARROW_QUERY, setMediaQuery } from '../setup/media';

const MODELER_KEY = 'wbk_01M8K940MODELER00000000000A_modelermodelermodelermodelermodelerm';
const REVIEWER_KEY = 'wbk_01M8K940REVIEWR0000000000B_reviewerreviewerreviewerreviewerrev';
const RAW_KEY = /\b(?:nav|shell|identity|state|common)\.[A-Za-z]+\b/;

test.afterEach(cleanup);

function answerEverything(stub: FetchStub, identity = identityAnswer('建模者', ['modeler'])): void {
  stub.handler = (call) => {
    if (call.path === '/api/identity') return identity;
    if (call.path === '/api/health') return healthAnswer();
    return errorAnswer(404, 'NOT_FOUND');
  };
}

/** Mount the app with the key that is already active (the "valid key" test entered it). */
async function mountShell(stub: FetchStub): Promise<void> {
  answerEverything(stub);
  act(() => navigate('/'));
  render(<App />);
  await waitFor(() => assert.ok(document.querySelector('.shell')));
}

async function enter(key: string): Promise<void> {
  const input = screen.getByLabelText('Key');
  fireEvent.change(input, { target: { value: key } });
  await act(async () => {
    fireEvent.click(screen.getByRole('button', { name: 'Enter' }));
  });
}

function storageText(): string {
  const parts: string[] = [];
  for (const storage of [window.localStorage, window.sessionStorage]) {
    for (let index = 0; index < storage.length; index += 1) {
      const name = storage.key(index) ?? '';
      parts.push(name, storage.getItem(name) ?? '');
    }
  }
  return parts.join('\n');
}

function assertNoKeyAnywhere(...keys: string[]): void {
  const places = { address: window.location.href, storage: storageText(), cookie: document.cookie, body: document.body.textContent ?? '' };
  for (const [where, text] of Object.entries(places)) {
    for (const key of keys) assert.equal(text.includes(key), false, `the key reached the ${where}`);
  }
}

function h1s(): HTMLElement[] {
  return screen.getAllByRole('heading', { level: 1 });
}

test('shell: without a key the gate is shown — one noun title, a password input, the only solid button — and no shell', async () => {
  const view = render(<App />);
  assert.equal(document.querySelector('.shell'), null);
  const titles = h1s();
  assert.equal(titles.length, 1);
  assert.equal(titles[0].textContent, 'Enter your key');
  const input = screen.getByLabelText('Key');
  assert.equal(input.getAttribute('type'), 'password');
  assert.equal(input.hasAttribute('readonly'), false, 'pasting is allowed');
  const buttons = screen.getAllByRole('button');
  assert.equal(buttons.length, 1, 'the screen has one button');
  assert.equal(buttons[0].textContent, 'Enter');
  assert.match(view.container.textContent ?? '', /kept only in this page's memory/);
  assert.equal(getActiveKey(), null);
});

test('shell: an invalid key shows the error under the input, keeps the input, stays at the gate, and leaks nothing', async () => {
  const stub = installFetchStub();
  try {
    stub.handler = () => errorAnswer(401, 'INVALID_KEY', '密钥无效');
    render(<App />);
    await enter('wbk_made_up_key_value');
    const alert = await screen.findByRole('alert');
    assert.match(alert.textContent ?? '', /The key is not valid/);
    assert.equal((screen.getByLabelText('Key') as HTMLInputElement).value, 'wbk_made_up_key_value', 'the input is kept');
    assert.equal(screen.getByLabelText('Key').getAttribute('aria-invalid'), 'true');
    assert.equal(document.querySelector('.shell'), null, 'still at the gate');
    assertNoKeyAnywhere('wbk_made_up_key_value');
    assert.equal(stub.calls.length, 1);
    assert.equal(stub.calls[0].headers['x-api-key'], 'wbk_made_up_key_value');
  } finally {
    stub.restore();
  }
});

test('shell: the server\'s ways of refusing each get their own copy at the gate', async () => {
  const stub = installFetchStub();
  try {
    render(<App />);
    const cases: [ReturnType<typeof errorAnswer>, RegExp][] = [
      [errorAnswer(503, 'IDENTITY_NOT_CONFIGURED', '服务端尚未配置任何身份'), /no identity configured yet/],
      [errorAnswer(403, 'HOST_NOT_ALLOWED', '主机不被允许'), /host or origin is not allowed/],
      [errorAnswer(403, 'ORIGIN_NOT_ALLOWED', '来源不被允许'), /host or origin is not allowed/],
      [errorAnswer(403, 'FORBIDDEN_ROLE', '当前身份没有角色'), /This identity has no role/],
    ];
    for (const [answer, expected] of cases) {
      stub.queue.push(answer);
      await enter('wbk_candidate');
      assert.match((await screen.findByRole('alert')).textContent ?? '', expected);
    }
    stub.handler = () => {
      throw new TypeError('fetch failed');
    };
    await enter('wbk_candidate');
    assert.match((await screen.findByRole('alert')).textContent ?? '', /Cannot reach the server/);
    assert.equal(document.querySelector('.shell'), null);
  } finally {
    stub.restore();
  }
});

test('shell: a valid key enters the shell with exactly one h1, the identity, and the server\'s capabilities', async () => {
  const stub = installFetchStub();
  try {
    answerEverything(stub);
    render(<App />);
    await enter(MODELER_KEY);
    await waitFor(() => assert.ok(document.querySelector('.shell')));
    const titles = h1s();
    assert.equal(titles.length, 1);
    assert.equal(titles[0].textContent, 'Overview');
    const identity = document.querySelector('.identity');
    assert.ok(identity);
    assert.match(identity.textContent ?? '', /Modeler/, 'the preset name follows the interface language (English here)');
    assert.match(identity.textContent ?? '', /modeler/);
    assert.match(identity.textContent ?? '', /Local/);
    const capabilities = screen.getByRole('table', { name: 'Server capabilities' });
    assert.match(capabilities.textContent ?? '', /Ontology serialization/);
    assert.match(capabilities.textContent ?? '', /Available/);
    assert.match(capabilities.textContent ?? '', /SHACL validation engine[\s\S]*?Unavailable/, 'an unavailable capability says so');
    assert.equal(getActiveKey(), MODELER_KEY);
    // The gate verifies the key, then the overview fetches the identity itself; both carry the key.
    const identityCalls = stub.calls.filter((call) => call.path === '/api/identity');
    assert.equal(identityCalls.length, 2);
    for (const call of identityCalls) assert.equal(call.headers['x-api-key'], MODELER_KEY);
    assert.equal(stub.calls.find((call) => call.path === '/api/health')?.headers['x-api-key'], MODELER_KEY);
    assertNoKeyAnywhere(MODELER_KEY);
    assert.equal(window.location.href, 'http://localhost/');
    assert.doesNotMatch(document.body.textContent ?? '', RAW_KEY, 'no raw key names anywhere');
  } finally {
    stub.restore();
  }
});

test('shell: every destination is reachable, each is one h1, undelivered ones say so with no table', async () => {
  const stub = installFetchStub();
  try {
    await mountShell(stub);
    // Every destination the navigation lists is reachable and says what it is.
    for (const route of navRoutes()) {
      act(() => navigate(route.path));
      const titles = h1s();
      assert.equal(titles.length, 1, route.path);
      assert.equal(titles[0].textContent, i18nLabel(route.labelKey), route.path);
      if (route.delivered) {
        assert.ok(screen.getByRole('table', { name: 'Server capabilities' }), route.path);
        assert.match(screen.getByRole('navigation', { name: 'Navigation' }).textContent ?? '', /Not delivered/, `${route.path} is marked in the navigation`);
      } else {
        assert.match(document.body.textContent ?? '', /This module has not been delivered/, route.path);
        assert.equal(document.querySelectorAll('table').length, 0, `${route.path} has no data table`);
      }
      // The current destination is marked as the current page.
      const current = screen.getAllByRole('link', { name: new RegExp(`^${i18nLabel(route.labelKey)}`) });
      assert.ok(current.length >= 1, route.path);
      for (const link of current) assert.equal(link.getAttribute('aria-current'), 'page', route.path);
    }
    act(() => navigate('/nowhere'));
    assert.equal(h1s()[0].textContent, 'Page not found');
    assert.match(document.body.textContent ?? '', /No page is registered at \/nowhere/);
    assert.ok(document.querySelector('main')?.textContent, 'not blank');
    fireEvent.click(screen.getByRole('link', { name: 'Back to overview' }));
    assert.equal(h1s()[0].textContent, 'Overview');
    // The debug entry (WP05) is registered but never in the navigation; `#dev` opens it from any page.
    assert.equal(navRoutes().length, 7);
    assert.deepEqual(routes.filter((route) => !route.nav).map((route) => route.path), ['/dev']);
    assert.equal(screen.getByRole('navigation', { name: 'Navigation' }).textContent?.includes('Debug page'), false, 'the navigation lists no debug entry');
    await act(async () => {
      window.history.pushState(null, '', '/#dev');
      window.dispatchEvent(new window.PopStateEvent('popstate'));
    });
    await waitFor(() => assert.equal(h1s()[0]?.textContent, 'Debug page'));
    act(() => navigate('/dev'));
    await waitFor(() => assert.equal(h1s()[0]?.textContent, 'Debug page'));
    act(() => navigate('/'));
    await waitFor(() => assert.equal(h1s()[0].textContent, 'Overview'));
  } finally {
    stub.restore();
  }
});

/** The English label of a `nav.*` key (the shell is in English here). */
function i18nLabel(key: string): string {
  const label = labels[key];
  assert.ok(label, `no English label for ${key}`);
  return label;
}
const labels: Record<string, string> = {
  'nav.overview': 'Overview',
  'nav.projects': 'Projects',
  'nav.ontology': 'Ontology',
  'nav.quality': 'Quality',
  'nav.versions': 'Versions',
  'nav.console': 'Tasks',
  'nav.governance': 'Governance',
  'nav.dev': 'Debug page',
};

test('shell: switching language changes the copy and <html lang>, remembers only that, and never shows a raw key', async () => {
  const stub = installFetchStub();
  try {
    await mountShell(stub);
    // The preset identity is product copy and follows the language (the user's finding in the demo).
    assert.match(document.querySelector('.identity')?.textContent ?? '', /Modeler/);
    assert.equal((document.body.textContent ?? '').includes('建模者'), false, 'no Chinese preset name in the English UI');
    // A name that is not a preset stays exactly as given (pure mapping; the store is untouched here).
    const { presetKeyOf } = await import('../../src/shell/identityName');
    assert.equal(presetKeyOf('审计员 Ada'), null);
    assert.equal(presetKeyOf('建模者'), 'modeler');
    assert.equal(presetKeyOf('Modeler'), 'modeler');
    assert.equal(presetKeyOf('评审者'), 'reviewer');
    assert.equal(presetKeyOf('Reviewer'), 'reviewer');
    assert.equal(presetKeyOf('发布者'), 'publisher');
    assert.equal(presetKeyOf('Publisher'), 'publisher');
    act(() => changeLanguage('zh'));
    await waitFor(() => assert.equal(h1s()[0].textContent, '概览'));
    assert.equal(document.documentElement.lang, 'zh-CN');
    assert.equal(document.title, 'Semantica 本体建模工作台');
    assert.match(document.querySelector('.identity')?.textContent ?? '', /建模者/);
    assert.match(document.body.textContent ?? '', /未交付/);
    assert.ok(screen.getByRole('navigation', { name: '导航' }));
    assert.doesNotMatch(document.body.textContent ?? '', RAW_KEY);
    assert.equal(window.localStorage.length, 1, 'the language choice is the only stored thing');
    assert.equal(window.localStorage.getItem('semantica.workbench.lang'), 'zh');

    fireEvent.click(screen.getByRole('button', { name: /English$/ }));
    await waitFor(() => assert.equal(h1s()[0].textContent, 'Overview'));
    assert.equal(document.documentElement.lang, 'en');
    assert.equal(document.title, 'Semantica Ontology Workbench');
    assert.equal(window.localStorage.getItem('semantica.workbench.lang'), 'en');
  } finally {
    stub.restore();
    act(() => changeLanguage('en'));
  }
});

test('shell: states are reachable by address', async () => {
  const stub = installFetchStub();
  try {
    await mountShell(stub);
    const cases: [string, RegExp][] = [
      ['error', /Something went wrong/],
      ['offline', /Offline/],
      ['forbidden', /No permission/],
      ['empty', /Nothing here yet/],
      ['not-delivered', /This module has not been delivered/],
    ];
    for (const [state, expected] of cases) {
      act(() => navigate('/', state));
      assert.equal(h1s()[0].textContent, 'Overview', state);
      assert.match(document.querySelector('main')?.textContent ?? '', expected);
    }
    act(() => navigate('/'));
    await waitFor(() => assert.match(document.querySelector('main')?.textContent ?? '', /Healthy/));
  } finally {
    stub.restore();
  }
});

test('shell: one navigation bar — expanded by default, folded to icons by the button, a panel on narrow screens', async () => {
  const stub = installFetchStub();
  try {
    await mountShell(stub);
    const bar = () => document.querySelector('#sidebar') as HTMLElement;
    assert.equal(bar().classList.contains('sidebar--folded'), false, 'wide: expanded by default');
    assert.ok(bar().querySelector('.sidebar__label'), 'rows carry their names');
    assert.match(bar().textContent ?? '', /Not delivered/, 'undelivered ones carry their badge');
    assert.equal(bar().querySelectorAll('.sidebar__item').length, navRoutes().length);

    // Under 980px the bar folds to icons; every row keeps its accessible name.
    act(() => setMediaQuery(NARROW_QUERY, true));
    await waitFor(() => assert.ok(bar().classList.contains('sidebar--folded')));
    assert.equal(document.querySelector('.sidebar--drawer'), null, 'nothing floats until asked');
    for (const route of navRoutes()) {
      const item = within(bar()).getByRole('link', { name: i18nLabel(route.labelKey) });
      assert.equal(item.closest('#sidebar') !== null, true, `${route.path} is on the bar`);
    }
    // The button unfolds a panel over the content; choosing a page closes it.
    fireEvent.click(screen.getByRole('button', { name: 'Expand navigation' }));
    await waitFor(() => assert.ok(document.querySelector('.sidebar--drawer')));
    const drawer = document.querySelector('.sidebar--drawer') as HTMLElement;
    assert.equal(drawer.querySelectorAll('.sidebar__item').length, navRoutes().length);
    fireEvent.click(within(drawer).getByRole('link', { name: /Projects/ }));
    await waitFor(() => assert.equal(document.querySelector('.sidebar--drawer'), null, 'choosing a page closes the panel'));
    assert.equal(h1s()[0].textContent, 'Projects');

    // Back on a wide screen the panel is gone and the button folds or unfolds in place (retreat step 1).
    act(() => setMediaQuery(NARROW_QUERY, false));
    await waitFor(() => assert.equal(bar().classList.contains('sidebar--folded'), false));
    assert.equal(document.querySelector('.sidebar--drawer'), null);
    fireEvent.click(screen.getByRole('button', { name: 'Collapse navigation' }));
    await waitFor(() => assert.ok(bar().classList.contains('sidebar--folded')));
    assert.equal(bar().querySelectorAll('.sidebar__item').length, navRoutes().length, 'folded rows are still there, icons only');
    fireEvent.click(screen.getByRole('button', { name: 'Expand navigation' }));
    await waitFor(() => assert.equal(bar().classList.contains('sidebar--folded'), false));
  } finally {
    stub.restore();
    act(() => setMediaQuery(NARROW_QUERY, false));
  }
});

test('shell: switching to another verified identity changes the identity area and the key in use', async () => {
  const stub = installFetchStub();
  try {
    await mountShell(stub);
    act(() => changeLanguage('en'));
    await waitFor(() => assert.equal(h1s()[0].textContent, 'Overview'));
    // The gate is reached again through "Use another key".
    fireEvent.click(screen.getByRole('button', { name: 'Use another key' }));
    await screen.findByRole('heading', { name: 'Enter your key' });
    assert.equal(getActiveKey(), null);
    answerEverything(stub, identityAnswer('评审者', ['reviewer'], '01REVIEWER0000000000000000'));
    await enter(REVIEWER_KEY);
    await waitFor(() => assert.ok(document.querySelector('.shell')));
    const identity = document.querySelector('.identity');
    assert.ok(identity);
    assert.match(identity.textContent ?? '', /Reviewer/, 'the reviewer preset is English in the English UI');
    assert.match(identity.textContent ?? '', /reviewer/);
    assert.equal(listVerifiedIdentities().length, 2);
    assertNoKeyAnywhere(MODELER_KEY, REVIEWER_KEY);
    // Back to the first identity without typing its key again.
    fireEvent.click(screen.getByRole('button', { name: 'Switch to Modeler' }));
    assert.equal(getActiveKey(), MODELER_KEY);
  } finally {
    stub.restore();
  }
});

test('shell: a 401 while the shell is open returns to the gate', async () => {
  const stub = installFetchStub();
  try {
    await mountShell(stub);
    stub.handler = () => errorAnswer(401, 'INVALID_KEY', '密钥无效');
    act(() => navigate('/quality'));
    act(() => navigate('/'));
    act(() => navigate('/quality'));
    act(() => navigate('/'));
    await screen.findByRole('heading', { name: 'Enter your key' });
    assert.equal(document.querySelector('.shell'), null);
    assert.equal(getActiveKey(), null);
  } finally {
    stub.restore();
  }
});

test('shell: a render error inside the shell is the fatal state, never a white page', async () => {
  const quiet = mock.method(console, 'error', () => undefined);
  try {
    function Bomb(): never {
      throw new TypeError('boom');
    }
    const view = render(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>,
    );
    assert.match(screen.getByRole('alert').textContent ?? '', /The workbench could not display this page/);
    assert.ok(view.container.textContent);
  } finally {
    quiet.mock.restore();
  }
});

test('shell: stylesheets outside tokens.css carry no literal colour, and the selected states are a neutral pill with no bar', () => {
  const read = (relative: string) => readFileSync(new URL(relative, import.meta.url), 'utf8');
  const shell = read('../../src/shell/shell.css');
  const base = read('../../src/styles/base.css');
  for (const [name, css] of [
    ['shell.css', shell],
    ['base.css', base],
  ] as const) {
    assert.doesNotMatch(css, /#[0-9a-fA-F]{3,8}\b/, `${name} has no colour literals`);
    assert.doesNotMatch(css, /\brgba?\(|\bhsla?\(/, `${name} has no colour functions`);
  }
  // Every declaration block whose selector list contains the selector as a whole selector.
  const withoutComments = shell.replace(/\/\*[\s\S]*?\*\//g, '');
  const blocksOf = (_css: string, selector: string) =>
    [...withoutComments.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
      .filter((match) => match[1].split(',').some((part) => part.trim() === selector))
      .map((match) => match[2]);
  for (const selector of ['.sidebar__item--selected']) {
    const blocks = blocksOf(shell, selector);
    assert.ok(blocks.length >= 1, selector);
    for (const block of blocks) {
      assert.match(block, /background: var\(--active\)/, `${selector} is the neutral pill`);
      assert.doesNotMatch(block, /border|box-shadow|outline/, `${selector} has no bar and no shadow`);
    }
  }
  assert.match(blocksOf(shell, '.sidebar--folded').join(), /width: var\(--rail-width\)/);
  assert.equal(/\.rail\b/.test(shell), false, 'the two-bar layout is gone');
  assert.match(blocksOf(shell, '.shell__body').join(), /grid-template-columns: auto minmax\(0, 1fr\) auto/, 'one track per child; the content track can shrink');
  assert.match(blocksOf(shell, '.sidebar').join(), /width: var\(--sidebar-width\)/);
});
