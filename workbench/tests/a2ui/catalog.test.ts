// The startup comparison: equal hashes pass, any difference refuses to render with both hashes named.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { builtInCatalog, CatalogMismatchError, hashPrefix, verifyCatalogHashes } from '../../src/features/a2ui/catalog';
import { golden, goldenHash } from './helpers';

const remote = { catalogId: 'https://semantica.dev/a2ui/ontology-workbench/v1', protocolVersion: '1.0', sha256: goldenHash() };

test('a2ui catalog: the built-in hash is the golden one and equal hashes verify', () => {
  assert.equal(builtInCatalog.sha256, goldenHash());
  assert.deepEqual(builtInCatalog.catalog, golden('catalog.json'));
  verifyCatalogHashes(builtInCatalog, remote);
});

test('a2ui catalog: a flipped digit is refused with both hashes in the message', () => {
  const local = { ...remote, sha256: (remote.sha256[0] === '0' ? '1' : '0') + remote.sha256.slice(1) };
  assert.throws(
    () => verifyCatalogHashes(local, remote),
    (e: unknown) => e instanceof CatalogMismatchError && e.message.includes(local.sha256) && e.message.includes(remote.sha256) && /目录哈希不一致/.test(e.message),
  );
  assert.equal(hashPrefix(local.sha256).length, 12);
});

test('a2ui catalog: identity, version and shape are checked before the hash', () => {
  assert.throws(() => verifyCatalogHashes(remote, { ...remote, catalogId: 'https://elsewhere.test/x' }), /目录标识不一致/);
  assert.throws(() => verifyCatalogHashes(remote, { ...remote, protocolVersion: '0.9' }), /协议版本不一致/);
  assert.throws(() => verifyCatalogHashes(remote, { ...remote, sha256: 'abc' }), /格式不对/);
});
