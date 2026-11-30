// `--import` entry: serve `virtual:a2ui-catalog` and `virtual:a2ui-samples`
// under plain Node with the same bytes Vite produces at build time. The two
// sources are computed here, at startup (top-level await is fine in an
// `--import` module); the hooks themselves are synchronous
// (`module.registerHooks`, Node >= 24), so nothing runs on another thread.
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';

import { buildCatalog } from '../../scripts/support/a2ui-catalog.mjs';

const VIRTUAL_CATALOG = 'virtual:a2ui-catalog';
const VIRTUAL_SAMPLES = 'virtual:a2ui-samples';
const SAMPLE_FILE = new URL('../../../tests/workbench/a2ui/golden/base/handwritten-card.json', import.meta.url);

const built = buildCatalog();
const sources = new Map([
  [VIRTUAL_CATALOG, `export const catalog = ${JSON.stringify(built.merged)};\nexport const sha256 = ${JSON.stringify(built.sha256)};\n`],
]);
function sampleSource() {
  const sample = JSON.parse(readFileSync(SAMPLE_FILE, 'utf8'));
  return `export const handwrittenCard = ${JSON.stringify(sample)};\n`;
}

registerHooks({
  resolve(specifier, context, nextResolve) {
    if (sources.has(specifier) || specifier === VIRTUAL_SAMPLES) {
      return { url: specifier, format: 'module', shortCircuit: true };
    }
    return nextResolve(specifier, context);
  },
  load(url, context, nextLoad) {
    if (sources.has(url)) return { format: 'module', shortCircuit: true, source: sources.get(url) };
    if (url === VIRTUAL_SAMPLES) return { format: 'module', shortCircuit: true, source: sampleSource() };
    return nextLoad(url, context);
  },
});
