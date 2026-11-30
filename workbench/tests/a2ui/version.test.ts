// T025 step 3: the processor factory sets protocol 1.0 on both options, and
// attaches the error hooks before anything can be fed.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { basicCatalog } from '@a2ui/web_core/catalogs/basic/v1';

import { BASIC_CATALOG_ID, PROTOCOL_VERSION } from '../../src/features/a2ui/processor';
import { feed, makeProcessor } from './helpers';

test('a2ui: the factory sets version and validationConfig.targetVersion to the 1.0 literal', () => {
  const { made } = makeProcessor();
  // The options live in private fields of the installed class (TypeScript-private, plain properties at runtime).
  const internals = made.processor as unknown as { defaultVersion?: string; validationConfig?: { targetVersion?: string; allowUnknownElements?: boolean } };
  assert.equal(PROTOCOL_VERSION, '1.0');
  assert.equal(internals.defaultVersion, '1.0', 'options.version');
  assert.equal(internals.validationConfig?.targetVersion, '1.0', 'options.validationConfig.targetVersion');
  assert.equal(internals.validationConfig?.allowUnknownElements, false, 'strict: an undeclared component is refused');
  // The same fact seen from outside: the capabilities the processor reports are for 1.0.
  // The same fact seen from outside: the capabilities are keyed by protocol version.
  const capabilities = made.processor.getRendererCapabilities({ versions: ['1.0'] }) as Record<string, unknown>;
  assert.deepEqual(Object.keys(capabilities), ['1.0']);
  assert.deepEqual((capabilities['1.0'] as { supportedCatalogIds: string[] }).supportedCatalogIds, [BASIC_CATALOG_ID, 'https://semantica.dev/a2ui/ontology-workbench/v1']);
  made.dispose();
});

test('a2ui: the catalog ids are the installed ones, not remembered ones', () => {
  assert.equal(BASIC_CATALOG_ID, basicCatalog.id);
  assert.equal(basicCatalog.protocolVersion, '1.0');
  assert.equal(basicCatalog.id, 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json');
});

test('a2ui: the error hooks are registered before any message is fed', () => {
  const { made } = makeProcessor();
  // Right after the factory returns, before any message: both hooks exist.
  const internals = made.processor as unknown as { errorHandler?: unknown };
  assert.equal(typeof internals.errorHandler, 'function');
  // A message that names a surface that does not exist is refused on both channels at once.
  const result = feed(made, [{ version: '1.0', updateDataModel: { surfaceId: 'nowhere', path: '/', value: 1 } }]);
  assert.equal(result.since.processor, 1);
  assert.equal(result.since.surface, 1);
  assert.equal(result.channel.total, 2);
  assert.equal(made.errors.list()[0].code, 'INTEGRITY_ERROR');
  made.dispose();
});

test('a2ui: a message of another protocol version is refused because targetVersion is set', () => {
  const { made } = makeProcessor();
  const result = feed(made, [{ version: '0.9', createSurface: { surfaceId: 's', catalogId: BASIC_CATALOG_ID } }]);
  assert.ok(result.channel.total >= 1, 'the 0.9 message is not silently accepted');
  assert.match(made.errors.list()[0].message, /does not match expected target version '1.0'/);
  assert.equal(made.processor.getSurface('s'), undefined);
  made.dispose();
});
