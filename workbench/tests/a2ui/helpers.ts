// Shared by the A2UI tests: a processor with fake local context and a
// recording transport; golden samples read from the Python-exported files.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { createProcessor, type A2uiProcessor } from '../../src/features/a2ui/processor';
import { recordingTransport } from '../../src/features/a2ui/outbound';

export const GOLDEN = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../tests/workbench/a2ui/golden/base');

export function golden<T = any>(name: string): T {
  return JSON.parse(readFileSync(path.join(GOLDEN, name), 'utf8')) as T;
}

export function goldenHash(): string {
  return readFileSync(path.join(GOLDEN, 'catalog.sha256'), 'utf8').trim();
}

export interface FakeLocal {
  opened: string[];
  copied: string[];
}

export function makeProcessor(basic?: readonly string[]): { made: A2uiProcessor; local: FakeLocal; transport: ReturnType<typeof recordingTransport> } {
  const local: FakeLocal = { opened: [], copied: [] };
  const transport = recordingTransport();
  const made = createProcessor({
    local: {
      locale: 'zh-CN',
      onOpenEvidence: (ref) => void local.opened.push(ref),
      copy: async (text) => void local.copied.push(text),
    },
    transport: transport.send,
    basic,
  });
  return { made, local, transport };
}

/** Run one surface id through a fresh processor and return the surfaces' states. */
export function feed(made: A2uiProcessor, messages: readonly unknown[]) {
  const before = made.errors.counts();
  const returned = made.feed(messages);
  return { returned, channel: made.errors.counts(), since: {
    processor: made.errors.counts().processor - before.processor,
    surface: made.errors.counts().surface - before.surface,
  } };
}
