// Where the real app's entry point lives, for the e2e run and the review
// scripts. Order: an explicit override, the checkout's own virtualenv (a lane
// worktree has one at its root), then whatever `semantica-workbench` is on PATH.
import { existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const E2E_PORT = 8795;

/** Path of the one-time key relay socket of a server started on `port` (see e2e-server.mjs). */
export function keySocketPath(port = E2E_PORT) {
  return `/tmp/semantica-workbench-keys-${port}.sock`;
}

/** `[command, ...args]` that runs the real application. */
export function resolveWorkbenchCommand() {
  if (process.env.SEMANTICA_WORKBENCH) return [process.env.SEMANTICA_WORKBENCH];
  const here = dirname(fileURLToPath(import.meta.url)); // <repo>/workbench/tests/setup
  const local = resolve(here, '../../../.venv/bin/semantica-workbench');
  if (existsSync(local)) return [local];
  return ['semantica-workbench'];
}
