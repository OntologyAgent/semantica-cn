// The one place that talks to the server and the one place that reads the
// key. Every request carries `X-API-Key`; a non-2xx answer is parsed into the
// unified error shape once, here.
import { clearActiveKey, getActiveKey } from '../security/keys';

/** A non-2xx answer from the server, already in the contract's error shape. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: unknown;

  constructor(status: number, code: string, message: string, details: unknown = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }

  /** 503 IDENTITY_NOT_CONFIGURED: the server has no identity yet — its own way out. */
  get identityNotConfigured(): boolean {
    return this.status === 503 && this.code === 'IDENTITY_NOT_CONFIGURED';
  }

  /** 403 HOST_NOT_ALLOWED / ORIGIN_NOT_ALLOWED: a deployment problem, not a role problem. */
  get hostNotAllowed(): boolean {
    return this.status === 403 && (this.code === 'HOST_NOT_ALLOWED' || this.code === 'ORIGIN_NOT_ALLOWED');
  }

  /** 403 of any other kind: the identity lacks the role the page needs. */
  get forbiddenRole(): boolean {
    return this.status === 403 && !this.hostNotAllowed;
  }
}

/** The server could not be reached at all. */
export class OfflineError extends Error {
  constructor() {
    super('offline');
    this.name = 'OfflineError';
  }
}

export type Listener = (event: 'unauthorized') => void;
const listeners = new Set<Listener>();

/** Be told when the server rejected the key (the shell returns to the key gate). */
export function onUnauthorized(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

type HeadersInit = Record<string, string>;

async function readError(response: Response): Promise<ApiError> {
  let code = `HTTP_${response.status}`;
  let message = '';
  let details: unknown = null;
  try {
    const body = (await response.json()) as { error?: { code?: string; message?: string; details?: unknown } };
    if (body && typeof body === 'object' && body.error && typeof body.error.code === 'string') {
      code = body.error.code;
      message = typeof body.error.message === 'string' ? body.error.message : '';
      details = body.error.details ?? null;
    }
  } catch {
    // Not JSON (a proxy's error page): keep the generic code.
  }
  if (!message) message = `Request failed (${response.status})`;
  return new ApiError(response.status, code, message, details);
}

/**
 * `fetch` with the key attached and the error shape parsed.
 * Never includes the key in anything it throws.
 */
export async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers: HeadersInit = {};
  const given = init.headers;
  if (given instanceof Headers) {
    given.forEach((value, name) => {
      headers[name] = value;
    });
  } else if (Array.isArray(given)) {
    for (const [name, value] of given) headers[name] = value;
  } else if (given) {
    Object.assign(headers, given);
  }
  const key = getActiveKey();
  if (key !== null) headers['X-API-Key'] = key;

  let response: Response;
  try {
    response = await fetch(path, { ...init, headers, credentials: 'same-origin', cache: 'no-store' });
  } catch {
    throw new OfflineError(); // the fetch error may echo the request headers: drop it
  }
  if (!response.ok) {
    const error = await readError(response);
    if (response.status === 401) {
      clearActiveKey();
      for (const listener of listeners) listener('unauthorized');
    }
    throw error;
  }
  return response;
}

export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await request(path, { headers: { Accept: 'application/json' }, signal });
  return (await response.json()) as T;
}

export async function sendJson<T>(path: string, method: 'POST' | 'PUT' | 'PATCH' | 'DELETE', body?: unknown): Promise<T> {
  const response = await request(path, {
    method,
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
