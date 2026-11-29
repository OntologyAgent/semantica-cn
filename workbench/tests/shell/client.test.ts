import assert from 'node:assert/strict';
import { afterEach, test } from 'node:test';

import { ApiError, getJson, OfflineError, request, requestWithKey, sendJson } from '../../src/api/client';
import { enterWithKey, verifyKey } from '../../src/api/identity';
import {
  clearActiveKey,
  getActiveKey,
  getActiveIdentity,
  rememberIdentity,
  subscribeEvents,
  type KeysEvent,
  type Identity,
} from '../../src/security/keys';
import { errorAnswer, identityAnswer, installFetchStub, type FetchStub } from '../setup/fetch-stub';

const KEY = 'wbk_01M8TEST0000000000000000X0_secretsecretsecretsecretsecretsecretsecre';
const MODELER: Identity = { id: '01M', display_name: '建模者', roles: ['modeler'], assurance: 'local' };

let stub: FetchStub | null = null;
afterEach(() => {
  stub?.restore();
  stub = null;
});

function events(): { seen: KeysEvent[]; stop: () => void } {
  const seen: KeysEvent[] = [];
  const stop = subscribeEvents((event) => seen.push(event));
  return { seen, stop };
}

test('client: a request carries the active key as X-API-Key and nothing else identifies the person', async () => {
  stub = installFetchStub();
  stub.queue.push({ status: 200, body: { ok: true } });
  setActiveForTest(KEY);
  const value = await getJson<{ ok: boolean }>('/api/health');
  assert.deepEqual(value, { ok: true });
  assert.equal(stub.calls.length, 1);
  assert.equal(stub.calls[0].path, '/api/health');
  assert.equal(stub.calls[0].headers['x-api-key'], KEY);
  assert.equal(stub.calls[0].headers['accept'], 'application/json');
  // No cookies, no query string, no credentials: the header is the whole story.
  assert.equal(stub.calls[0].path.includes(KEY), false);
  assert.equal(stub.calls[0].headers['authorization'], undefined);
});

test('client: without a key nothing is sent and the error names no key', async () => {
  stub = installFetchStub();
  clearActiveKey();
  await assert.rejects(request('/api/health'), (error: unknown) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.code, 'NO_KEY');
    assert.equal(String(error).includes('wbk_'), false);
    return true;
  });
  assert.equal(stub.calls.length, 0);
});

test('client: a non-2xx answer becomes one ApiError in the server error shape, without the key', async () => {
  stub = installFetchStub();
  setActiveForTest(KEY);
  stub.queue.push(errorAnswer(403, 'FORBIDDEN_ROLE', '当前身份没有角色'));
  const error = await rejectionOf(getJson('/api/projects'));
  assert.ok(error instanceof ApiError);
  assert.equal(error.status, 403);
  assert.equal(error.code, 'FORBIDDEN_ROLE');
  assert.equal(error.message, '当前身份没有角色');
  assert.equal(error.hostNotAllowed, false);
  assert.equal(error.forbiddenRole, true);
  assert.equal(JSON.stringify(error).includes(KEY.slice(4)), false);
  assert.equal(String(error).includes(KEY), false);
});

test('client: the error classes tell the three ways of being refused apart', () => {
  const notConfigured = new ApiError(503, 'IDENTITY_NOT_CONFIGURED', 'x');
  const host = new ApiError(403, 'HOST_NOT_ALLOWED', 'x');
  const origin = new ApiError(403, 'ORIGIN_NOT_ALLOWED', 'x');
  const role = new ApiError(403, 'FORBIDDEN_ROLE', 'x');
  const invalid = new ApiError(401, 'INVALID_KEY', 'x');
  assert.equal(notConfigured.identityNotConfigured, true);
  assert.equal(role.identityNotConfigured, false);
  assert.equal(host.hostNotAllowed, true);
  assert.equal(origin.hostNotAllowed, true);
  assert.equal(host.forbiddenRole, false);
  assert.equal(role.hostNotAllowed, false);
  assert.equal(role.forbiddenRole, true);
  assert.equal(invalid.forbiddenRole, false);
  assert.equal(invalid.hostNotAllowed, false);
});

test('client: an error page that is not JSON keeps a generic code', async () => {
  stub = installFetchStub();
  setActiveForTest(KEY);
  stub.queue.push({ status: 502, body: '<html>bad gateway</html>', headers: { 'content-type': 'text/html' } });
  const error = await rejectionOf(request('/api/health'));
  assert.ok(error instanceof ApiError);
  assert.equal(error.status, 502);
  assert.equal(error.code, 'HTTP_502');
  assert.equal(error.message, 'Request failed (502)');
});

test('client: a 401 forgets the active key, tells the shell, and is still thrown', async () => {
  stub = installFetchStub();
  setActiveForTest(KEY);
  const { seen, stop } = events();
  stub.queue.push(errorAnswer(401, 'INVALID_KEY', '密钥无效'));
  const error = await rejectionOf(request('/api/health'));
  assert.ok(error instanceof ApiError);
  assert.equal(error.status, 401);
  assert.equal(getActiveKey(), null);
  assert.deepEqual(seen, ['unauthorized']);
  stop();
});

test('client: a candidate key rejected with 401 leaves the active key alone', async () => {
  stub = installFetchStub();
  setActiveForTest(KEY);
  stub.queue.push(errorAnswer(401, 'INVALID_KEY', '密钥无效'));
  const error = await rejectionOf(requestWithKey('wbk_candidate', '/api/identity'));
  assert.ok(error instanceof ApiError);
  assert.equal(error.status, 401);
  assert.equal(getActiveKey(), KEY, 'the gate is checking a candidate, not the active key');
  assert.equal(stub.calls[0].headers['x-api-key'], 'wbk_candidate');
});

test('client: a network failure is an OfflineError that carries no request details', async () => {
  stub = installFetchStub();
  setActiveForTest(KEY);
  const failure = new TypeError(`fetch failed for ${KEY}`); // Node's error may echo request details
  stub.handler = () => {
    throw failure;
  };
  const error = await rejectionOf(request('/api/health'));
  assert.ok(error instanceof OfflineError);
  assert.equal(error.message, 'offline');
  assert.equal(error.cause, undefined);
  assert.equal(String(error.stack).includes(KEY), false);
});

test('client: sendJson sends the method and body; 204 yields nothing', async () => {
  stub = installFetchStub();
  setActiveForTest(KEY);
  stub.queue.push({ status: 204 });
  assert.equal(await sendJson('/api/projects/x', 'DELETE'), undefined);
  stub.queue.push({ status: 201, body: { id: 'x' } });
  assert.deepEqual(await sendJson('/api/projects', 'POST', { name: 'demo' }), { id: 'x' });
  assert.equal(stub.calls[0].method, 'DELETE');
  assert.equal(stub.calls[1].method, 'POST');
  assert.equal(stub.calls[1].body, JSON.stringify({ name: 'demo' }));
  assert.equal(stub.calls[1].headers['content-type'], 'application/json');
});

test('identity: verifyKey asks /api/identity with the candidate key only in the header', async () => {
  stub = installFetchStub();
  clearActiveKey();
  stub.queue.push(identityAnswer('建模者', ['modeler']));
  const identity = await verifyKey(KEY);
  assert.deepEqual(identity, { id: '01MODELER00000000000000000', display_name: '建模者', roles: ['modeler'], assurance: 'local' });
  assert.equal(stub.calls.length, 1);
  assert.equal(stub.calls[0].path, '/api/identity');
  assert.equal(stub.calls[0].headers['x-api-key'], KEY);
  assert.equal(getActiveKey(), null, 'verifying alone does not activate the key');
});

test('identity: enterWithKey activates a verified key and only reports a rejected one', async () => {
  stub = installFetchStub();
  clearActiveKey();
  stub.queue.push(errorAnswer(401, 'INVALID_KEY', '密钥无效'));
  const rejected = await enterWithKey('wbk_wrong');
  assert.equal(rejected.kind, 'rejected');
  assert.ok(rejected.kind === 'rejected' && rejected.error.status === 401);
  assert.equal(getActiveKey(), null);

  stub.queue.push(identityAnswer('建模者', ['modeler']));
  const accepted = await enterWithKey(KEY);
  assert.equal(accepted.kind, 'authenticated');
  assert.equal(getActiveKey(), KEY);
  assert.deepEqual(getActiveIdentity(), { ...MODELER, id: '01MODELER00000000000000000' });
  // Offline stays an exception: the gate shows its own message for it.
  stub.handler = () => {
    throw new TypeError('fetch failed');
  };
  await assert.rejects(enterWithKey(KEY), OfflineError);
});

test('identity: rememberIdentity is what the gate calls on success', () => {
  rememberIdentity(MODELER, 'wbk_remembered');
  assert.equal(getActiveKey(), 'wbk_remembered');
  assert.equal(getActiveIdentity(), MODELER);
});

function setActiveForTest(key: string): void {
  rememberIdentity(MODELER, key);
}

async function rejectionOf(promise: Promise<unknown>): Promise<Error> {
  try {
    await promise;
  } catch (error) {
    assert.ok(error instanceof Error, `expected an Error, got ${String(error)}`);
    return error;
  }
  throw new Error('expected the request to fail');
}
