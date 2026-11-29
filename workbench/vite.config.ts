// The workbench's only build entry. Two rules are load-bearing here:
//   * the output goes to the Python package's own `static/` directory — never
//     to `../semantica/static`, which Explorer's build empties;
//   * the build target and the dev pre-bundle target agree, so esbuild never
//     lowers syntax in one place and not the other (see explorer/vite.config.ts).
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const here = path.dirname(fileURLToPath(import.meta.url));
export const OUT_DIR = path.resolve(here, '../semantica/workbench/static');

export default defineConfig({
  plugins: [react()],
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
