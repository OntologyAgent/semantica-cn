// The workbench's only build entry. Two rules are load-bearing here:
//   * the output goes to the Python package's own `static/` directory — never
//     to `../semantica/static`, which Explorer's build empties;
//   * the build target and the dev pre-bundle target agree, so esbuild never
//     lowers syntax in one place and not the other (see explorer/vite.config.ts).
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig, type Plugin } from 'vite';

import { buildCatalog, REPO_ROOT } from './scripts/support/a2ui-catalog.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
export const OUT_DIR = path.resolve(here, '../semantica/workbench/static');
const VIRTUAL_ID = 'virtual:a2ui-catalog';
const RESOLVED_ID = '\0' + VIRTUAL_ID;
const SAMPLES_ID = 'virtual:a2ui-samples';
const SAMPLES_RESOLVED = '\0' + SAMPLES_ID;

/**
 * `virtual:a2ui-catalog` (WP05): the domain catalog merged and hashed at build
 * time with the same rule as `semantica/workbench/a2ui/loader.py`. No network;
 * WP11 adding `a2ui/cards/*.json` changes the hash without touching code here.
 */
function a2uiCatalog(): Plugin {
  let source: string | null = null;
  return {
    name: 'semantica-a2ui-catalog',
    enforce: 'pre',
    resolveId(id) {
      if (id === VIRTUAL_ID) return RESOLVED_ID;
      if (id === SAMPLES_ID) return SAMPLES_RESOLVED;
      return null;
    },
    load(id) {
      if (id === RESOLVED_ID) {
        if (source === null) {
          const built = buildCatalog();
          source = `export const catalog = ${JSON.stringify(built.merged)};\nexport const sha256 = ${JSON.stringify(built.sha256)};\n`;
        }
        return source;
      }
      if (id === SAMPLES_RESOLVED) {
        // The dev page's handwritten card is the golden sample Python exports
        // (tests/workbench/a2ui/golden/base): one definition, two consumers.
        const sample = JSON.parse(readFileSync(path.join(REPO_ROOT, 'tests/workbench/a2ui/golden/base/handwritten-card.json'), 'utf8'));
        return `export const handwrittenCard = ${JSON.stringify(sample)};\n`;
      }
      return null;
    },
  };
}

export default defineConfig({
  plugins: [a2uiCatalog(), react()],
  base: '/',
  build: {
    outDir: OUT_DIR,
    emptyOutDir: true, // our own directory; nothing else writes here
    target: 'esnext',
  },
  optimizeDeps: {
    esbuildOptions: { target: 'esbuild' },
  },
  server: {
    // Local development only. End-to-end tests and demos always run against
    // the built files served by `semantica-workbench`, never this server.
    proxy: {
      '/api': 'http://127.0.0.1:8765',
    },
  },
});
