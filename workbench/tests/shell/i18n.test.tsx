// Both halves of the i18n contract: every key of one resource exists in the
// other with a non-empty value, no key renders as its own name, and the
// document language follows the switch.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import en from '../../src/i18n/en.json';
import zh from '../../src/i18n/zh.json';
import { changeLanguage, LANGUAGE_STORAGE_KEY, resolveInitialLanguage, syncDocumentLanguage } from '../../src/i18n';
import { i18n, leafKeys } from '../setup/i18n';

const EN = leafKeys(en.translation);
const ZH = leafKeys(zh.translation);

/** `t` for a dynamic key: the typed `t` only accepts literal keys (that is its job). */
const text = (key: string, options: Record<string, unknown>): string => i18n.t(key as never, options as never) as unknown as string;

test('i18n: both resources have exactly the same keys', () => {
  assert.deepEqual([...ZH].sort(), [...EN].sort());
  assert.ok(EN.length > 50, `only ${EN.length} keys`);
});

test('i18n: every key resolves to a non-empty text that is not the key itself', async () => {
  for (const language of ['en', 'zh'] as const) {
    await i18n.changeLanguage(language);
    // Every interpolation placeholder gets a value, so a leftover `{{…}}` is a real defect.
    const params = { time: 'T', name: 'N', path: '/p', type: 'T', count: 1, prefix: 'abc', names: 'X', missing: 'Y', unknown: 'Z', listed: 'L', loaded: 'D' };
    for (const key of EN) {
      const value = text(key, params);
      assert.ok(typeof value === 'string' && value.trim().length > 0, `${key} is empty in ${language}`);
      assert.notEqual(value, key, `${key} is not translated in ${language}`);
      assert.equal(value.includes('{{'), false, `${key} left uninterpolated in ${language}`);
    }
  }
});

test('i18n: a copy-pasted resource would show — the two languages share at most the language names', () => {
  const shared = EN.filter((key) => text(key, { lng: 'en' }) === text(key, { lng: 'zh' }));
  assert.deepEqual(shared.sort(), ['shell.languageEn', 'shell.languageZh']);
});

test('i18n: switching language keeps <html lang> and the title in step and stores only the choice', async () => {
  changeLanguage('zh');
  await i18n.changeLanguage('zh');
  assert.equal(document.documentElement.lang, 'zh-CN');
  assert.equal(document.title, 'Semantica 本体建模工作台');
  assert.equal(window.localStorage.length, 1);
  assert.equal(window.localStorage.getItem(LANGUAGE_STORAGE_KEY), 'zh');
  assert.equal(window.sessionStorage.length, 0);
  changeLanguage('en');
  await i18n.changeLanguage('en');
  assert.equal(document.documentElement.lang, 'en');
  assert.equal(document.title, 'Semantica Ontology Workbench');
  assert.equal(window.localStorage.getItem(LANGUAGE_STORAGE_KEY), 'en');
  syncDocumentLanguage('zh');
  assert.equal(document.documentElement.lang, 'zh-CN');
});

test('i18n: the initial language is resolved from ?lang=, then the stored choice, then the browser', () => {
  window.localStorage.clear();
  assert.equal(resolveInitialLanguage(), 'en'); // jsdom's navigator.language is en-US
  window.history.replaceState(null, '', '/?lang=zh');
  assert.equal(resolveInitialLanguage(), 'zh');
  window.history.replaceState(null, '', '/?lang=fr');
  assert.equal(resolveInitialLanguage(), 'en', 'an unsupported ?lang= is ignored');
  window.history.replaceState(null, '', '/');
  window.localStorage.setItem(LANGUAGE_STORAGE_KEY, 'zh');
  assert.equal(resolveInitialLanguage(), 'zh');
  window.localStorage.setItem(LANGUAGE_STORAGE_KEY, 'xx');
  assert.equal(resolveInitialLanguage(), 'en');
  window.localStorage.removeItem(LANGUAGE_STORAGE_KEY);
});

test('i18n: a Chinese browser gets Chinese first', () => {
  window.localStorage.clear();
  Object.defineProperty(window.navigator, 'language', { configurable: true, value: 'zh-CN' });
  try {
    assert.equal(resolveInitialLanguage(), 'zh');
  } finally {
    Object.defineProperty(window.navigator, 'language', { configurable: true, value: 'en-US' });
  }
});
