// A `fetch` stub for the unit tests: records every call (method, path,
// headers) and answers from a queue or a handler. The shell never needs a
// backend for its unit tests.
export interface RecordedCall {
  path: string;
  method: string;
  /** Lower-cased header names → values, as sent by the application. */
  headers: Record<string, string>;
  body: string | null;
}

export interface StubAnswer {
  status?: number;
  body?: unknown;
  headers?: Record<string, string>;
}

export type FetchHandler = (call: RecordedCall) => StubAnswer | Promise<StubAnswer>;

export interface FetchStub {
  calls: RecordedCall[];
  /** Answers consumed in order; when empty, `handler` decides; default 404. */
  queue: StubAnswer[];
  handler: FetchHandler | null;
  /** Remove the stub and forget the calls. */
  restore(): void;
}

function flatten(headers: HeadersInit | undefined): Record<string, string> {
  const flat: Record<string, string> = {};
  if (headers instanceof Headers) {
    headers.forEach((value, name) => {
      flat[name.toLowerCase()] = value;
    });
  } else if (Array.isArray(headers)) {
    for (const [name, value] of headers) flat[name.toLowerCase()] = value;
  } else if (headers) {
    for (const [name, value] of Object.entries(headers)) flat[name.toLowerCase()] = String(value);
  }
  return flat;
}

function toResponse(answer: StubAnswer): Response {
  const status = answer.status ?? 200;
  const body = answer.body === undefined ? null : answer.body;
  const headers = { 'content-type': 'application/json', ...(answer.headers ?? {}) };
  return new Response(status === 204 || body === null ? null : JSON.stringify(body), { status, headers });
}

/** Install the stub on `globalThis.fetch`; call `restore()` when done. */
export function installFetchStub(): FetchStub {
  const original = globalThis.fetch;
  const stub: FetchStub = {
    calls: [],
    queue: [],
    handler: null,
    restore() {
      globalThis.fetch = original;
    },
  };
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
    const call: RecordedCall = {
      path,
      method: init?.method ?? 'GET',
      headers: flatten(init?.headers),
      body: typeof init?.body === 'string' ? init.body : null,
    };
    stub.calls.push(call);
    const queued = stub.queue.length > 0 ? stub.queue.shift() : undefined;
    const answer = queued ?? stub.handler?.(call) ?? { status: 404 };
    return toResponse(await answer);
  }) as typeof fetch;
  return stub;
}

/** A typical `/api/identity` answer for the preset roles. */
export function identityAnswer(displayName: string, roles: string[], id = '01MODELER00000000000000000'): StubAnswer {
  return { status: 200, body: { id, display_name: displayName, roles, assurance: 'local' } };
}

/** The error shape every non-2xx answer of the server uses. */
export function errorAnswer(status: number, code: string, message = 'error'): StubAnswer {
  return { status, body: { error: { code, message, details: null } } };
}

export function healthAnswer(overrides: Record<string, unknown> = {}): StubAnswer {
  return {
    status: 200,
    body: {
      status: 'ok',
      capabilities: { serialization: true, shacl: false },
      identity_configured: true,
      frontend_present: true,
      decision_model: false,
      ...overrides,
    },
  };
}
