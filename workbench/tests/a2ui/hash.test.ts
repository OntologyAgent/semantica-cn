// Review round 1, R2: the Node hash mirror must be equivalent to Python's
// for everything a catalog file can contain — proven on a tricky fixture
// both sides hash (the digest is pinned next to it), and by refusing what
// neither side can reproduce.
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test } from 'node:test';

import {
  CATALOG_ID,
  CatalogError,
  MAX_SAFE_INTEGER,
  assertIntegerNumberTokens,
  buildCatalog,
  canonicalJson,
  catalogSha256,
  mergeDocuments,
  readCatalogFiles,
} from '../../scripts/support/a2ui-catalog.mjs';
import { GOLDEN, golden, goldenHash } from './helpers';

const TRICKY_SHA = readFileSync(path.join(GOLDEN, 'tricky-document.sha256'), 'utf8').trim();

test('a2ui hash: the tricky document hashes to the digest Python computed', () => {
  const tricky = golden('tricky-document.json');
  assert.equal(catalogSha256(mergeDocuments([['tricky-document.json', tricky]])), TRICKY_SHA);
  assert.equal(buildCatalog().sha256, goldenHash(), 'the shipped catalog is unchanged by the stricter rules');
});

test('a2ui hash: the serializer writes keys in code-point order itself, whatever JavaScript property order is', () => {
  assert.equal(
    canonicalJson({ b: 1, 10: 'x', 9: 'y', 1: 'z', a: 2, B: 3 }).toString(),
    '{"1":"z","10":"x","9":"y","B":3,"a":2,"b":1}',
  );
  assert.equal(canonicalJson({ 名: 1, 名前: 2, 'A': 3, a: 4 }).toString(), '{"A":3,"a":4,"名":1,"名前":2}');
  assert.equal(canonicalJson([]).toString(), '[]');
  assert.equal(canonicalJson({}).toString(), '{}');
  assert.equal(canonicalJson({ s: 'é 👨‍👩‍👧‍👦 "q" \\ \n\t\u0001' }).toString(), '{"s":"é 👨‍👩‍👧‍👦 \\"q\\" \\\\ \\n\\t\\u0001"}');
  assert.equal(canonicalJson({ n: [null, true, false, 0, -1] }).toString(), '{"n":[null,true,false,0,-1]}');
});

test('a2ui hash: the fixture tells code-point order from UTF-16 code-unit order', () => {
  const tricky = golden('tricky-document.json');
  const keys = Object.keys(tricky.components.Tricky.properties);
  assert.ok(keys.includes('\ue000') && keys.includes('𐀀'), 'the discriminating pair is in the fixture');
  const text = canonicalJson(mergeDocuments([['tricky-document.json', tricky]])).toString();
  assert.ok(text.indexOf('"\ue000"') < text.indexOf('"𐀀"'), 'code-point order: U+E000 before U+10000 (code units would reverse them)');
  // A plain sort() would pass every other assertion in this file.
  const sortedByUnits = [...keys].sort();
  assert.equal(sortedByUnits.indexOf('𐀀') < sortedByUnits.indexOf('\ue000'), true, 'and that is exactly what the wrong order looks like');
  assert.throws(() => canonicalJson({ 'bad\udcff': 1 }), /lone surrogate in key/);
  assert.throws(() => mergeDocuments([['d', { components: { Bad: { type: 'object', properties: { component: { const: 'Bad' } }, 'x\udcff': 1 } } }]]), /lone surrogate in key/);
});

test('a2ui hash: astral characters are fine, lone surrogates are refused', () => {
  assert.equal(catalogSha256(mergeDocuments([['d', { messages: { 'a2ui.x': { en: '👨‍👩‍👧‍👦', zh: '中' } } }]])).length, 64);
  assert.throws(() => canonicalJson({ s: 'bad \ud800 here' }), /lone surrogate/);
  assert.throws(() => canonicalJson({ s: '\udc00' }), /lone surrogate/);
  assert.throws(() => canonicalJson({ s: 'x\udfff' }), /lone surrogate/);
  assert.equal(canonicalJson({ s: '\ud83d\udc68' }).toString(), '{"s":"👨"}', 'a valid pair passes');
});

test('a2ui hash: non-integer and unsafe numbers are refused with a location', () => {
  const tricky = golden('tricky-document.json');
  const withValue = (value: unknown) => ({ ...tricky, components: { ...tricky.components, Tricky: { ...tricky.components.Tricky, x: value } } });
  for (const value of [1e16, 1e-7, MAX_SAFE_INTEGER + 1, -MAX_SAFE_INTEGER - 1, Number.NaN, Number.POSITIVE_INFINITY]) {
    assert.throws(() => mergeDocuments([['cards/x.json', withValue(value)]]), (e: unknown) => e instanceof CatalogError && /Tricky\.x/.test(e.message), String(value));
  }
  assert.equal(typeof catalogSha256(mergeDocuments([['cards/x.json', withValue(MAX_SAFE_INTEGER)]])), 'string');
  assert.throws(() => canonicalJson({ x: 1.5 }), /non-integer or unsafe number/);
  assert.throws(() => canonicalJson({ x: () => 1 }), /unsupported value/);
});

test('a2ui hash: a float written in a file is caught in the text, because JSON.parse would already have made it an integer', () => {
  assert.throws(() => assertIntegerNumberTokens('{"a": 1.0}', 'x.json'), /x\.json: non-integer number 1\.0/);
  assert.throws(() => assertIntegerNumberTokens('{"a": -0.0}', 'x.json'), /-0\.0/);
  assert.throws(() => assertIntegerNumberTokens('{"a": [1, 2.5e3]}', 'x.json'), /2\.5e3/);
  assert.throws(() => assertIntegerNumberTokens('{"a": 1E+2}', 'x.json'), /1E\+2/);
  // inside strings, and as plain integers, nothing fires
  assert.doesNotThrow(() => assertIntegerNumberTokens('{"a": 1, "b": "1.0 and 2e3 \\" 3.5", "c": -12, "d": "e\\\\\\"}', 'ok.json'));
  assert.doesNotThrow(() => assertIntegerNumberTokens(JSON.stringify(golden('tricky-document.json')), 'ok.json'));
});

test('a2ui hash: the loader refuses such a card file before anything is hashed', () => {
  const root = mkdtempSync(path.join(tmpdir(), 'a2ui-float-'));
  mkdirSync(path.join(root, 'a2ui', 'cards'), { recursive: true });
  // The merged golden is in array form; a catalog file needs the map form, so write a minimal one.
  writeFileSync(path.join(root, 'a2ui', 'catalog.json'), JSON.stringify({ catalogId: CATALOG_ID, protocolVersion: '1.0' }));
  writeFileSync(path.join(root, 'a2ui', 'cards', 'one.json'), '{"components":{"OneCard":{"type":"object","properties":{"component":{"const":"OneCard"},"minimum":1.0}}}}');
  assert.throws(() => readCatalogFiles(root), (e: unknown) => e instanceof CatalogError && /one.json: non-integer number 1.0/.test(e.message));
  writeFileSync(path.join(root, 'a2ui', 'cards', 'one.json'), '{"components":{"OneCard":{"type":"object","properties":{"component":{"const":"OneCard"},"maximum":9007199254740993}}}}');
  assert.throws(() => readCatalogFiles(root), (e: unknown) => e instanceof CatalogError && /beyond 2\^53-1/.test(e.message));
  writeFileSync(path.join(root, 'a2ui', 'cards', 'one.json'), '{"components":{"OneCard":{"type":"object","properties":{"component":{"const":"OneCard"},"note":"bad \\ud800 here"}}}}');
  assert.throws(() => readCatalogFiles(root), (e: unknown) => e instanceof CatalogError && /lone surrogate/.test(e.message));
  writeFileSync(path.join(root, 'a2ui', 'cards', 'one.json'), '{"components":{"OneCard":{"type":"object","properties":{"component":{"const":"OneCard"},"note":"é 👨‍👩‍👧‍👦"}}}}');
  const documents = readCatalogFiles(root);
  assert.equal(documents.length, 2);
  assert.equal(catalogSha256(mergeDocuments(documents)).length, 64);
});
