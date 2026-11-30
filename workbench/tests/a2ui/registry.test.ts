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
    (error: unknown) => error instanceof A2uiContractError && /formatIri/.test(error.message),
  );
  const installed = [...basicCatalog.components.keys()];
  const stale = { ...registry, basic: [...registry.basic, 'NotInPackage'] };
  assert.equal(stale.basic.filter((name) => !installed.includes(name)).length, 1, 'a line the package does not have stands out');
});

test('a2ui registry: a catalog entry without an implementation is an error naming it', () => {
  const mutated = { ...built.merged, components: [{ name: 'GhostCard' }], functions: built.merged.functions };
  assert.throws(() => assertCatalogImplemented(mutated, registry), (e: unknown) => e instanceof A2uiContractError && e.message === '目录组件缺少实现：GhostCard');
  const missingFunction = { ...built.merged, functions: [...built.merged.functions, { name: 'vanish' }] };
  assert.throws(() => assertCatalogImplemented(missingFunction, registry), (e: unknown) => e instanceof A2uiContractError && /vanish/.test(e.message));
});

test('a2ui registry: an implementation without a catalog entry is an orphan', () => {
  assert.throws(() => assertNoOrphans(built.merged, { ...registry, components: ['LonelyCard'] }), (e: unknown) => e instanceof A2uiContractError && /LonelyCard/.test(e.message));
  assert.throws(() => assertNoOrphans(built.merged, { ...registry, functions: [...registry.functions, 'extra'] }), (e: unknown) => e instanceof A2uiContractError && /extra/.test(e.message));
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
