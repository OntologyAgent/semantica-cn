// The Playwright `webServer`: starts the REAL application (semantica-workbench)
// on a temporary workspace, captures the three preset keys the application
// prints once on first start, and hands them to the test process over a Unix
// socket (owner-only) — never through a file, never through Playwright's
// output. When the run ends the application is stopped and the workspace is
// deleted. The same module, imported, serves the review scripts directly.
//
//   node tests/setup/e2e-server.mjs [--port 8795]
import { spawn } from 'node:child_process';
import { chmodSync, mkdtempSync, readdirSync, rmSync, statSync, unlinkSync } from 'node:fs';
import { createConnection, createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

import { E2E_PORT, keySocketPath, resolveWorkbenchCommand } from './workbench-command.mjs';

const KEY_PATTERN = /\twbk_[A-Za-z0-9_-]{20,}$/;

/**
 * Start the application on a fresh temporary workspace.
 * Returns `{ baseUrl, port, workspace, keys, ready, stop }`; `keys` maps the
 * display names (建模者 / 评审者 / 发布者) to their plaintext key and lives in
 * this process's memory only.
 */
/** Workspaces a killed run left behind (they hold hashes only) are removed once they are half an hour old. */
function removeStaleWorkspaces() {
  const prefix = 'semantica-workbench-e2e-';
  for (const name of readdirSync(tmpdir())) {
    if (!name.startsWith(prefix)) continue;
    const path = join(tmpdir(), name);
    try {
      if (Date.now() - statSync(path).mtimeMs > 30 * 60_000) rmSync(path, { recursive: true, force: true });
    } catch {
      // someone else is cleaning up at the same time
    }
  }
}

export async function launchWorkbench({ port = E2E_PORT, host = '127.0.0.1' } = {}) {
  removeStaleWorkspaces();
  const workspace = mkdtempSync(join(tmpdir(), 'semantica-workbench-e2e-'));
  const socketPath = keySocketPath(port);
  const [command, ...baseArgs] = resolveWorkbenchCommand();
  const args = [...baseArgs, '--host', host, '--port', String(port), '--no-browser', '--workspace', workspace];
  const child = spawn(command, args, { stdio: ['ignore', 'pipe', 'pipe'] });
  const keys = {};
  const baseUrl = `http://${host}:${port}`;

  // Lines that carry a key never leave this process; everything else is passed through.
  let pending = '';
  child.stdout.setEncoding('utf8');
  child.stdout.on('data', (chunk) => {
    pending += chunk;
    let newline;
    while ((newline = pending.indexOf('\n')) >= 0) {
      const line = pending.slice(0, newline);
      pending = pending.slice(newline + 1);
      if (KEY_PATTERN.test(line)) {
        const [name, , key] = line.split('\t');
        keys[name] = key;
      } else if (line.trim()) {
        process.stdout.write(`[workbench] ${line}\n`);
      }
    }
  });
  // uvicorn's access log: routine 2xx/304 lines are dropped (one per request,
  // far too chatty under Playwright's [WebServer] prefix); anything else passes.
  const ROUTINE_ACCESS = /^INFO:\s+[\d.:]+ - "[A-Z]+ [^"]+" (?:200|304)\b.*$/;
  let pendingErr = '';
  child.stderr.setEncoding('utf8');
  child.stderr.on('data', (chunk) => {
    pendingErr += chunk;
    let newline;
    while ((newline = pendingErr.indexOf('\n')) >= 0) {
      const line = pendingErr.slice(0, newline);
      pendingErr = pendingErr.slice(newline + 1);
      if (!ROUTINE_ACCESS.test(line)) process.stderr.write(`${line}\n`);
    }
  });

  const exitInfo = { code: null, signal: null };
  const exited = new Promise((resolve) => child.once('exit', (code, signal) => resolve(Object.assign(exitInfo, { code, signal }))));

  const relay = createServer((socket) => {
    socket.end(JSON.stringify(keys));
  });
  const ready = (async () => {
    const deadline = Date.now() + 60_000;
    let lastError = null;
    while (Date.now() < deadline) {
      if (exitInfo.code !== null || exitInfo.signal !== null) {
        throw new Error(`semantica-workbench exited early (${exitInfo.signal ?? exitInfo.code}); see its output above`);
      }
      try {
        const response = await fetch(`${baseUrl}/api/health`);
        if (response.ok) break;
      } catch (error) {
        lastError = error;
      }
      await new Promise((resolve) => setTimeout(resolve, 200));
      if (Date.now() >= deadline) throw new Error(`semantica-workbench did not answer on ${baseUrl}: ${lastError}`);
    }
    // The keys are printed before the server binds; wait for all three regardless.
    const names = ['建模者', '评审者', '发布者'];
    while (names.some((name) => !keys[name])) {
      if (Date.now() >= deadline) throw new Error('the application did not print its three preset keys');
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
    try {
      unlinkSync(socketPath);
    } catch {
      // no previous socket
    }
    await new Promise((resolve, reject) => {
      relay.once('error', reject);
      relay.listen(socketPath, resolve);
    });
    chmodSync(socketPath, 0o600);
    return keys;
  })();

  async function stop() {
    if (exitInfo.code === null && exitInfo.signal === null) {
      child.kill('SIGTERM');
      const force = setTimeout(() => child.kill('SIGKILL'), 5000);
      await exited;
      clearTimeout(force);
    }
    await new Promise((resolve) => relay.close(() => resolve()));
    try {
      unlinkSync(socketPath);
    } catch {
      // already gone
    }
    rmSync(workspace, { recursive: true, force: true });
  }

  return { baseUrl, port, workspace, keys, ready, exited, stop };
}

/** Read the keys a `e2e-server.mjs` process serves on its socket (test-process memory only). */
export function readKeysFromRelay(port = E2E_PORT) {
  const socketPath = keySocketPath(port);
  return new Promise((resolve, reject) => {
    const deadline = setTimeout(() => reject(new Error(`no key relay on ${socketPath}`)), 15_000);
    const socket = createConnection(socketPath);
    let body = '';
    socket.setEncoding('utf8');
    socket.on('data', (chunk) => (body += chunk));
    socket.on('end', () => {
      clearTimeout(deadline);
      try {
        resolve(JSON.parse(body));
      } catch (error) {
        reject(error);
      }
    });
    socket.on('error', (error) => {
      clearTimeout(deadline);
      reject(error);
    });
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const portArg = process.argv.indexOf('--port');
  const port = portArg >= 0 ? Number(process.argv[portArg + 1]) : E2E_PORT;
  const server = await launchWorkbench({ port });
  let stopping = false;
  const shutdown = async (signal) => {
    if (stopping) return;
    stopping = true;
    await server.stop();
    process.exit(0);
  };
  for (const signal of ['SIGTERM', 'SIGINT', 'SIGHUP']) {
    process.on(signal, () => shutdown(signal));
  }
  process.on('exit', () => {
    // Synchronous last resort if an exit slipped past the handlers.
    try {
      rmSync(server.workspace, { recursive: true, force: true });
      unlinkSync(keySocketPath(port));
    } catch {
      // nothing left to remove
    }
  });
  await server.ready;
  console.log(`[e2e-server] semantica-workbench on ${server.baseUrl}, workspace ${server.workspace}`);
  const result = await server.exited;
  console.log(`[e2e-server] application exited (${result.signal ?? result.code})`);
  await server.stop();
  process.exit(0);
}
