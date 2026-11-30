// T027 step 4: the golden samples through the application's own processor
// factory and host (NFR-005), with the hooks attached before anything is fed.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';

import { MessageProcessor } from '@a2ui/web_core';
import { cleanup, render } from '@testing-library/react';
import { act } from 'react';

import '../setup/i18n';
import { A2uiHost, UnknownComponent, unknownComponents, unresolvableTypes, withComponentAnnotation, annotatedBasicCatalog } from '../../src/features/a2ui/host';
import { registry } from '../../src/features/a2ui/registry';
import { feed, GOLDEN, golden, makeProcessor } from './helpers';

test.afterEach(cleanup);

const CARD = golden('handwritten-card.json');
const SAMPLE_BASIC = ['Card', 'Column', 'Divider', 'Text'];

function mount(made: ReturnType<typeof makeProcessor>['made']) {
  return render(<A2uiHost processor={made.processor} channel={made.errors} copyLabel="复制" />);
}

function annotations(container: HTMLElement): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const element of container.querySelectorAll('[data-a2ui-component]')) {
    const name = element.getAttribute('data-a2ui-component') ?? '';
    counts[name] = (counts[name] ?? 0) + 1;
  }
  return counts;
}

function unknowns(container: HTMLElement): string[] {
  return [...container.querySelectorAll('[data-a2ui-unknown]')].map((element) => element.getAttribute('data-a2ui-unknown') ?? '');
}

/** The zero-error verdict the dev page shows: both channels empty and nothing unknown on screen. */
function zeroErrors(made: ReturnType<typeof makeProcessor>['made'], container: HTMLElement): boolean {
  const counts = made.errors.counts();
  return counts.processor === 0 && counts.surface === 0 && unknowns(container).length === 0;
}

async function settle() {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 60));
  });
}

/** Dispose inside act(): the processor's dispose deletes surfaces, which the mounted host hears; the Markdown renderer also settles here. */
async function disposeIn(made: ReturnType<typeof makeProcessor>['made']) {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 20));
    made.dispose();
    await new Promise((resolve) => setTimeout(resolve, 10));
  });
}

/** Feed inside act(): the host's surface list updates from the processor's events. */
function feedIn(made: ReturnType<typeof makeProcessor>['made'], messages: readonly unknown[]) {
  let result!: ReturnType<typeof feed>;
  act(() => {
    result = feed(made, messages);
  });
  return result;
}

test('a2ui golden: the handwritten card renders with zero errors and every component annotated', async () => {
  const { made } = makeProcessor();
  const result = feedIn(made, CARD.messages);
  assert.deepEqual([result.channel.processor, result.channel.surface], [0, 0], JSON.stringify(made.errors.list()));
  assert.deepEqual(result.returned, []);
  const view = mount(made);
  await settle();
  const counts = annotations(view.container);
  for (const name of SAMPLE_BASIC) assert.ok((counts[name] ?? 0) >= 1, `${name} rendered at least once: ${JSON.stringify(counts)}`);
  assert.deepEqual(unknowns(view.container), []);
  assert.equal(zeroErrors(made, view.container), true);
  assert.match(view.container.textContent ?? '', /示例数据 · 手写卡片/);
  assert.equal(made.processor.getSurface(CARD.surfaceId)?.componentsModel.componentsMap.size, 7);
  await disposeIn(made);
});

test('a2ui golden: every component the catalog and the samples use is rendered at least once', async () => {
  // The merged catalog's own components (none in M0 — WP11 appends them) plus every Basic Catalog component the samples name.
  const merged = golden('catalog.json');
  const used = new Set<string>(merged.components.map((entry: any) => entry.name));
  for (const name of ['handwritten-card.json', 'reconnect.json', 'missing-impl.json']) {
    const sample = golden(name);
    for (const message of sample.messages ?? sample.first ?? []) {
      for (const c of (message as any).updateComponents?.components ?? []) used.add(c.component);
    }
  }
  const { made } = makeProcessor();
  feedIn(made, CARD.messages);
  const view = mount(made);
  await settle();
  const counts = annotations(view.container);
  assert.deepEqual(Object.keys(counts).sort(), [...SAMPLE_BASIC].sort());
  for (const name of used) if (name !== 'MissingImplCard') assert.ok(counts[name] >= 1, `${name} missing`);
  await disposeIn(made);
});

test('a2ui golden: a reconnect batch with data updates only is applied silently', async () => {
  const sample = golden('reconnect.json');
  const { made } = makeProcessor();
  feedIn(made, sample.first);
  const view = mount(made);
  await settle();
  assert.equal(zeroErrors(made, view.container), true);
  const again = feedIn(made, sample.reconnect);
  assert.deepEqual([again.since.processor, again.since.surface], [0, 0]);
  await settle();
  assert.match(view.container.textContent ?? '', /续接后的标题/);
  assert.equal(made.processor.model.surfacesMap.size, 1);
  assert.equal(zeroErrors(made, view.container), true);
  await disposeIn(made);
});

test('a2ui golden: creating the same surface twice is an integrity error on both channels, once each', async () => {
  const sample = golden('duplicate-create.json');
  const { made } = makeProcessor();
  const result = feed(made, sample.messages);
  assert.deepEqual([result.since.processor, result.since.surface], [1, 1], JSON.stringify(made.errors.list()));
  assert.equal(made.errors.list().filter((e) => e.code === 'INTEGRITY_ERROR').length, 2);
  assert.match(made.errors.list()[0].message, /already exists/);
  assert.equal(made.processor.model.surfacesMap.size, 1);
  made.dispose();
});

test('a2ui golden: a declared-but-unimplemented component is intercepted — both channels once, a placeholder, and the zero-error verdict fails', async () => {
  const sample = golden('missing-impl.json');
  const { made } = makeProcessor();
  const result = feed(made, sample.messages);
  // The strict validator refuses the whole updateComponents message: the processor's handler and the surface's callback each see it once.
  assert.deepEqual([result.since.processor, result.since.surface], [1, 1], JSON.stringify(made.errors.list()));
  // The installed processor dispatches to the surface first, then calls its own handler.
  const codes = made.errors.list().map((e) => `${e.source}:${e.code}`).sort();
  assert.deepEqual(codes, ['processor:VALIDATION_FAILED', 'surface:VALIDATION_FAILED']);
  assert.match(made.errors.list()[0].message, /Unknown component type 'MissingImplCard'/);
  assert.equal(result.returned.length, 1);
  const view = mount(made);
  await settle();
  assert.deepEqual(unknowns(view.container), [sample.unknownType]);
  const placeholder = view.container.querySelector(`[data-a2ui-unknown="${sample.unknownType}"]`);
  assert.equal(placeholder?.getAttribute('role'), 'alert');
  assert.match(placeholder?.textContent ?? '', /MissingImplCard/);
  assert.equal(zeroErrors(made, view.container), false, 'the negative sample must fail the zero-error check');
  // Nothing of the refused message reached the surface.
  assert.equal(made.processor.getSurface(sample.surfaceId)?.componentsModel.componentsMap.size, 0);
  assert.deepEqual(annotations(view.container), {});
  await disposeIn(made);
});

test('a2ui golden: with a real implementation the negative sample would NOT be intercepted — proves the check is not vacuous', () => {
  const sample = golden('missing-impl.json');
  const messages = sample.messages.map((message: any) =>
    message.updateComponents
      ? { ...message, updateComponents: { ...message.updateComponents, components: message.updateComponents.components.map((c: any) => (c.component === sample.unknownType ? { id: c.id, component: 'Text', text: { '@path': '/title' } } : c)) } }
      : message,
  );
  const { made } = makeProcessor();
  const result = feed(made, messages);
  assert.deepEqual([result.since.processor, result.since.surface], [0, 0]);
  assert.deepEqual(result.returned, []);
  made.dispose();
});

test('a2ui mutation: removing one Basic Catalog implementation from the list turns the same sample red', async () => {
  const { made } = makeProcessor(registry.basic.filter((name) => name !== 'Divider'));
  const result = feedIn(made, CARD.messages);
  assert.equal(result.since.processor, 1, 'the card no longer validates');
  const view = mount(made);
  await settle();
  assert.deepEqual(unknowns(view.container), ['Divider']);
  assert.equal(zeroErrors(made, view.container), false);
  await disposeIn(made);
});

test('a2ui mutation: the processor list comes from the registry, so deleting a registry line is the same mutation', async () => {
  // The app builds the processor from registry.basic; a registry line that the
  // installed package does not have, or a package component the registry lacks,
  // is refused outright (registry.test.ts), and a missing one breaks the card.
  const missing = registry.basic.filter((name) => name !== 'Card');
  const { made } = makeProcessor(missing);
  const result = feedIn(made, CARD.messages);
  assert.equal(result.since.processor, 1);
  made.dispose();
});

test('a2ui host: a registered component no catalog declares is shown as unknown even when nothing errored (relaxed path)', async () => {
  // The installed renderer only reaches an `unknown-type` node under relaxed
  // validation; the app runs strict, but the host's scan must still catch it.
  const relaxed = new MessageProcessor([annotatedBasicCatalog()], undefined, {
    version: '1.0',
    validationConfig: { targetVersion: '1.0', allowUnknownElements: true },
  });
  relaxed.processMessagesWithErrors(golden('missing-impl.json').messages);
  const surface = relaxed.getSurface('missing-impl')!;
  assert.deepEqual(unresolvableTypes(surface), ['MissingImplCard']);
  assert.deepEqual(unknownComponents(surface, []), [{ type: 'MissingImplCard', error: undefined }]);
  const view = render(<UnknownComponent type="MissingImplCard" message="nothing" />);
  assert.equal(view.container.querySelector('[data-a2ui-unknown="MissingImplCard"]')?.getAttribute('role'), 'alert');
  relaxed.dispose();
});

test('a2ui host: withComponentAnnotation marks the root element, or wraps text', () => {
  const Element = withComponentAnnotation('FooCard', () => <div data-other="1">x</div>);
  const Text = withComponentAnnotation('BarCard', () => 'plain');
  const view = render(
    <>
      <Element />
      <Text />
    </>,
  );
  assert.equal(view.container.querySelector('[data-other]')?.getAttribute('data-a2ui-component'), 'FooCard');
  assert.equal(view.container.querySelector('span')?.getAttribute('data-a2ui-component'), 'BarCard');
});

test('a2ui: no forbidden spellings anywhere in the feature or the samples', () => {
  const files = ['processor.ts', 'host.tsx', 'registry.ts', 'errors.ts', 'functions.ts', 'markdown.ts', 'outbound.ts', 'catalog.ts'];
  for (const file of files) {
    const source = readFileSync(path.join(process.cwd(), 'src/features/a2ui', file), 'utf8');
    assert.equal(/beginStreamingUpdate|surfaceUpdate/.test(source), false, file);
  }
  const samples = readFileSync(path.join(GOLDEN, 'catalog.json'), 'utf8') + ['handwritten-card.json', 'reconnect.json', 'duplicate-create.json', 'missing-impl.json'].map((n) => readFileSync(path.join(GOLDEN, n), 'utf8')).join('');
  assert.equal(/beginStreamingUpdate|surfaceUpdate|"theme"/.test(samples), false);
  assert.equal(/"@path"/.test(samples), true);
});
