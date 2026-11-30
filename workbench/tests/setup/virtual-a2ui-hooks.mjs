// Loader hooks for `virtual:a2ui-catalog` under plain Node (the unit tests).
// Vite resolves that module at build time (vite.config.ts); here it resolves to
// the same bytes: the catalog merged and hashed by scripts/support/a2ui-catalog.mjs.


import { readFileSync } from 'node:fs';

const VIRTUAL = 'virtual:a2ui-catalog';
const SAMPLES = 'virtual:a2ui-samples';
const LIB = new URL('../../scripts/support/a2ui-catalog.mjs', import.meta.url).href;
const SAMPLE_FILE = new URL('../../../tests/workbench/a2ui/golden/base/handwritten-card.json', import.meta.url);

export async function resolve(specifier, context, nextResolve) {
  if (specifier === VIRTUAL || specifier === SAMPLES) return { url: specifier, format: 'module', shortCircuit: true };
  return nextResolve(specifier, context);
}

export async function load(url, context, nextLoad) {
  if (url === VIRTUAL) {
    const { buildCatalog } = await import(LIB);
    const built = buildCatalog();
    return {
      format: 'module',
      shortCircuit: true,
      source: `export const catalog = ${JSON.stringify(built.merged)};\nexport const sha256 = ${JSON.stringify(built.sha256)};\n`,
    };
  }
  if (url === SAMPLES) {
    const sample = JSON.parse(readFileSync(SAMPLE_FILE, 'utf8'));
    return { format: 'module', shortCircuit: true, source: `export const handwrittenCard = ${JSON.stringify(sample)};\n` };
  }
  return nextLoad(url, context);
}
