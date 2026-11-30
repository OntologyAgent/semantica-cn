// T026 steps 2–3: the local functions on their edge cases, and the upstream envelope.
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { formatBytes, formatIri, formatTimestamp, truncateMiddle } from '../../src/features/a2ui/functions';
import { feed, makeProcessor } from './helpers';

test('a2ui functions: formatIri keeps the local name and shortens the middle of the prefix', () => {
  assert.equal(formatIri('https://ontology.example.test/model#Person'), 'https://ontology.example.test/model#Person');
  assert.equal(formatIri('https://ontology.example.test/a/very/long/path/to/the/class/Person', 30), 'https://ont…/the/class/Person');
  assert.equal(formatIri('').length <= 48, true);
  assert.equal(formatIri('', 10), '');
  assert.equal(formatIri('Person'), 'Person');
  assert.equal(formatIri('https://x.test/', 5), 'x.test');
});

test('a2ui functions: truncateMiddle keeps head and tail and marks the cut', () => {
  assert.equal(truncateMiddle('abcdef', 10), 'abcdef');
  assert.equal(truncateMiddle('abcdef', 5), 'ab…ef');
  assert.equal(truncateMiddle('abcdef', 4), 'ab…f');
  assert.equal(truncateMiddle('abcdef', 1), '…');
  assert.equal(truncateMiddle('abcdef', 0), '');
  assert.equal(truncateMiddle('', 3), '');
});

test('a2ui functions: formatBytes shows a true zero, fixed decimals and locale separators', () => {
  assert.equal(formatBytes(0, 'en'), '0 B');
  assert.equal(formatBytes(0, 'zh-CN'), '0 B');
  assert.equal(formatBytes(1023, 'en'), '1,023 B');
  assert.equal(formatBytes(1536, 'en'), '1.5 KB');
  assert.equal(formatBytes(1536, 'de'), '1,5 KB');
  assert.equal(formatBytes(5 * 1024 ** 3, 'en'), '5.0 GB');
  assert.equal(formatBytes(-1, 'en'), '—');
  assert.equal(formatBytes(Number.NaN, 'en'), '—');
});

test('a2ui functions: formatTimestamp follows the interface language and passes bad input through', () => {
  const iso = '2026-11-30T01:02:03Z';
  assert.match(formatTimestamp(iso, 'en'), /2026/);
  assert.match(formatTimestamp(iso, 'zh-CN'), /2026/);
  assert.notEqual(formatTimestamp(iso, 'en'), formatTimestamp(iso, 'zh-CN'));
  assert.equal(formatTimestamp('not a date', 'en'), 'not a date');
});

test('a2ui functions: the six functions are in the processor\'s domain catalog and callable through it', () => {
  const { made } = makeProcessor();
  const domain = made.processor.catalogs.find((catalog) => catalog.id === 'https://semantica.dev/a2ui/ontology-workbench/v1');
  assert.ok(domain);
  assert.deepEqual([...domain.functions.keys()].sort(), ['copyText', 'formatBytes', 'formatIri', 'formatTimestamp', 'openEvidence', 'truncateMiddle']);
  assert.equal(domain.protocolVersion, '1.0');
  const truncate = domain.functions.get('truncateMiddle');
  assert.ok(truncate);
  const run = (truncate as unknown as { execute: (args: Record<string, unknown>) => unknown }).execute({ text: 'abcdef', max: 5 });
  assert.equal(run, 'ab…ef');
  made.dispose();
});

test('a2ui outbound: every upstream message carries the renderer capabilities with the locale, and the data model when a surface sends it', () => {
  const { made, transport } = makeProcessor();
  // The installed processor reports a surface's data model only when the surface was created with sendDataModel.
  feed(made, [
    { version: '1.0', createSurface: { surfaceId: 'dev-card', catalogId: 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json', sendDataModel: true } },
    { version: '1.0', updateDataModel: { surfaceId: 'dev-card', path: '/', value: { title: '示例数据' } } },
  ]);
  // Drive the outbound listener directly (no user gesture is possible in jsdom).
  const internals = made.processor as unknown as { invokeOutboundListener: (message: unknown) => void };
  internals.invokeOutboundListener({ version: '1.0', action: { name: 'noop' } });
  assert.equal(transport.envelopes.length, 1);
  const envelope = transport.envelopes[0];
  assert.equal(envelope.a2uiRendererCapabilities.locale, 'zh-CN');
  assert.ok(envelope.a2uiRendererCapabilities['1.0'], 'capabilities are keyed by protocol version');
  assert.deepEqual(envelope.a2uiRendererDataModel, { version: '1.0', surfaces: { 'dev-card': { title: '示例数据' } } });
  assert.equal((envelope.message as { action: { name: string } }).action.name, 'noop');
  made.dispose();
});

test('a2ui outbound: without a data model the envelope leaves the field out', () => {
  const { made, transport } = makeProcessor();
  feed(made, [{ version: '1.0', createSurface: { surfaceId: 'empty', catalogId: 'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json' } }]);
  const internals = made.processor as unknown as { invokeOutboundListener: (message: unknown) => void };
  internals.invokeOutboundListener({ version: '1.0', action: { name: 'noop' } });
  assert.equal('a2uiRendererDataModel' in transport.envelopes[0], false);
  made.dispose();
});
