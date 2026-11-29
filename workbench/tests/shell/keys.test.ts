import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  clearActiveKey,
  getActiveIdentity,
  getActiveKey,
  listVerifiedIdentities,
  rememberIdentity,
  reportUnauthorized,
  setActiveKey,
  subscribe,
  subscribeEvents,
  switchIdentity,
  type Identity,
} from '../../src/security/keys';

const MODELER: Identity = { id: '01M', display_name: '建模者', roles: ['modeler'], assurance: 'local' };
const REVIEWER: Identity = { id: '01R', display_name: '评审者', roles: ['reviewer'], assurance: 'local' };

function collect<T>(): { events: T[]; stop: () => void } {
  const events: T[] = [];
  const stop = subscribeEvents((event) => events.push(event as T));
  return { events, stop };
}

test('keys: no key is set at first and nothing is persisted', () => {
  assert.equal(getActiveKey(), null);
  assert.equal(getActiveIdentity(), null);
  assert.deepEqual(listVerifiedIdentities(), []);
  // The store never touches storage: only the language preference may exist.
  const stored = Object.keys(window.localStorage);
  assert.ok(stored.every((name) => name === 'semantica.workbench.lang'), stored.join());
  assert.equal(window.sessionStorage.length, 0);
  assert.equal(document.cookie, '');
});

test('keys: set, remember and switch keep the key in module memory only', () => {
  const seen: string[] = [];
  const stop = subscribe(() => seen.push('changed'));
  setActiveKey('wbk_typed');
  assert.equal(getActiveKey(), 'wbk_typed');
  assert.equal(getActiveIdentity(), null);

  rememberIdentity(MODELER, 'wbk_modeler');
  assert.equal(getActiveKey(), 'wbk_modeler');
  assert.deepEqual(getActiveIdentity(), MODELER);
  rememberIdentity(REVIEWER, 'wbk_reviewer');
  assert.equal(getActiveIdentity(), REVIEWER);

  assert.equal(switchIdentity(MODELER.id), true);
  assert.equal(getActiveKey(), 'wbk_modeler');
  assert.equal(switchIdentity('01 nobody'), false);
  assert.equal(getActiveKey(), 'wbk_modeler');
  assert.deepEqual(listVerifiedIdentities().map((identity) => identity.id), ['01M', '01R']);

  assert.ok(seen.length >= 4, `expected change notifications, saw ${seen.length}`);
  stop();
  // Nothing of this reached the document: no address change, no storage, no cookie.
  assert.equal(window.location.href, 'http://localhost/');
  assert.equal(window.localStorage.length, 0);
  assert.equal(document.cookie, '');
});

test('keys: clearing forgets the active key but keeps verified identities switchable', () => {
  clearActiveKey();
  assert.equal(getActiveKey(), null);
  assert.equal(getActiveIdentity(), null);
  assert.equal(listVerifiedIdentities().length, 2);
  assert.equal(switchIdentity(REVIEWER.id), true);
  assert.equal(getActiveKey(), 'wbk_reviewer');
});

test('keys: a rejected key is forgotten and the shell is told', () => {
  const { events, stop } = collect<'changed' | 'unauthorized'>();
  reportUnauthorized();
  assert.equal(getActiveKey(), null);
  assert.deepEqual(events, ['unauthorized']);
  stop();
  // Verified identities remain, so the person can switch back without retyping.
  assert.equal(switchIdentity(MODELER.id), true);
});

test('keys: an unsubscribed listener hears nothing more', () => {
  let calls = 0;
  const stop = subscribe(() => {
    calls += 1;
  });
  switchIdentity(REVIEWER.id);
  const before = calls;
  stop();
  switchIdentity(MODELER.id);
  assert.equal(calls, before);
});
