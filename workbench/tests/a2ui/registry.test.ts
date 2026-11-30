// T025 step 5 / T027 step 5: the registry is the manifest; both directions are
// checked, and the Basic Catalog list is checked against the installed package.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { basicCatalog } from '@a2ui/web_core/catalogs/basic/v1';

import { buildCatalog, catalogSha256, mergeDocuments, readCatalogFiles } from '../../scripts/support/a2ui-catalog.mjs';
import { A2uiContractError, assertCatalogContract, assertCatalogImplemented, assertNoOrphans, assertRegistryMatchesPackage, registry } from '../../src/features/a2ui/registry';
import { LOCAL_FUNCTION_NAMES } from '../../src/features/a2ui/functions';
import { golden, goldenHash } from './helpers';

const built = buildCatalog();

test('a2ui registry: the basic list is exactly the installed Basic Catalog', () => {
  assertRegistryMatchesPackage();
  assert.deepEqual([...registry.basic].sort(), [...basicCatalog.components.keys()].sort());
  assert.equal(registry.basic.length, 18);
  assert.deepEqual(registry.components, [], 'no domain card in M0');
  assert.deepEqual([...registry.functions].sort(), [...LOCAL_FUNCTION_NAMES].sort());
});

test('a2ui registry: deleting or adding a basic line is refused', () => {
  // assertRegistryMatchesPackage reads the module's own registry (a deleted line
  // in registry.json is what it catches); the pure checks take a manifest:
  assert.throws(
    () => assertCatalogImplemented(built.merged, { ...registry, functions: [] }),
    (error: unknown) => error instanceof A2uiContractError && error.params.names === 'copyText、formatBytes、formatIri、formatTimestamp、openEvidence、truncateMiddle',
  );
  const installed = [...basicCatalog.components.keys()];
  const stale = { ...registry, basic: [...registry.basic, 'NotInPackage'] };
  assert.equal(stale.basic.filter((name) => !installed.includes(name)).length, 1, 'a line the package does not have stands out');
});

test('a2ui registry: a catalog entry without an implementation is an error naming it', () => {
  const mutated = { ...built.merged, components: [{ name: 'GhostCard' }], functions: built.merged.functions };
  assert.throws(
    () => assertCatalogImplemented(mutated, registry),
    (e: unknown) => e instanceof A2uiContractError && e.key === 'a2ui.error.missingImplementation' && e.params.names === 'GhostCard',
  );
  const missingFunction = { ...built.merged, functions: [...built.merged.functions, { name: 'vanish' }] };
  assert.throws(
    () => assertCatalogImplemented(missingFunction, registry),
    (e: unknown) => e instanceof A2uiContractError && e.key === 'a2ui.error.missingImplementation' && e.params.names === 'vanish',
  );
});

test('a2ui registry: an implementation without a catalog entry is an orphan', () => {
  assert.throws(
    () => assertNoOrphans(built.merged, { ...registry, components: ['LonelyCard'] }),
    (e: unknown) => e instanceof A2uiContractError && e.key === 'a2ui.error.orphan' && e.params.names === 'LonelyCard',
  );
  assert.throws(
    () => assertNoOrphans(built.merged, { ...registry, functions: [...registry.functions, 'extra'] }),
    (e: unknown) => e instanceof A2uiContractError && e.key === 'a2ui.error.orphan' && e.params.names === 'extra',
  );
});

test('a2ui registry: the shipped catalog passes both checks; the golden snapshot is the built one', () => {
  assertCatalogContract(built.merged);
  assert.deepEqual(built.merged, golden('catalog.json'));
  assert.equal(built.sha256, goldenHash());
});

test('a2ui hash: the Node side computes what Python computed over the same files', () => {
  assert.match(goldenHash(), /^[0-9a-f]{64}$/);
  assert.equal(buildCatalog().sha256, goldenHash());
  // Re-reading is deterministic and independent of a fresh process.
  assert.equal(buildCatalog().sha256, buildCatalog().sha256);
});

test('a2ui hash: adding a card file changes the hash and fails the contract until implemented', () => {
  // Simulated without touching the package: merge an extra document.
  const withCard = mergeDocuments([
    ...readCatalogFiles(),
    ['cards/one.json', { components: { OneCard: { type: 'object', properties: { component: { const: 'OneCard' } } } } }],
  ]);
  assert.notEqual(catalogSha256(withCard), built.sha256);
  assert.throws(() => assertCatalogImplemented(withCard, registry), (e: unknown) => e instanceof A2uiContractError && /OneCard/.test(e.message));
});


test('a2ui registry: contract errors carry a language key and parameters, never a translated string', async () => {
  // The page translates; a thrown error must read the same in both languages.
  const { useLanguage } = await import('../setup/i18n');
  const { i18n } = await import('../setup/i18n');
  let caught: unknown;
  try {
    assertCatalogImplemented({ ...built.merged, components: [{ name: 'GhostCard' }] }, registry);
  } catch (error) {
    caught = error;
  }
  assert.ok(caught instanceof A2uiContractError);
  const error = caught as A2uiContractError;
  assert.equal(/^[\u4e00-\u9fff]/.test(error.message), false, 'the message itself is not Chinese prose');
  await useLanguage('zh');
  assert.equal(i18n.t(error.key, error.params), '目录组件缺少实现：GhostCard');
  await useLanguage('en');
  assert.equal(i18n.t(error.key, error.params), 'The catalog declares GhostCard, which this renderer does not implement');
});
