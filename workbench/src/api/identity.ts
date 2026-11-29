import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ApiError, getJson } from './client';
import { type Identity, rememberIdentity } from '../security/keys';

/** `GET /api/identity` for a candidate key: the server's view of who it belongs to. */
export async function verifyKey(key: string, signal?: AbortSignal): Promise<Identity> {
  const response = await fetch('/api/identity', {
    headers: { Accept: 'application/json', 'X-API-Key': key },
    credentials: 'same-origin',
    cache: 'no-store',
    signal,
  });
  if (!response.ok) {
    let code = `HTTP_${response.status}`;
    let message = '';
    let details: unknown = null;
    try {
      const body = (await response.json()) as { error?: { code?: string; message?: string; details?: unknown } };
      if (body?.error && typeof body.error.code === 'string') {
        code = body.error.code;
        message = body.error.message ?? '';
        details = body.error.details ?? null;
      }
    } catch {
      // keep the generic code
    }
    throw new ApiError(response.status, code, message || `Request failed (${response.status})`, details);
  }
  return (await response.json()) as Identity;
}

export type IdentityState =
  | { kind: 'idle' }
  | { kind: 'verifying' }
  | { kind: 'authenticated'; identity: Identity }
  | { kind: 'rejected'; error: ApiError };

/** Verify a key and, on success, make it the active one. */
export async function enterWithKey(key: string, signal?: AbortSignal): Promise<IdentityState> {
  try {
    const identity = await verifyKey(key, signal);
    rememberIdentity(identity, key);
    return { kind: 'authenticated', identity };
  } catch (error) {
    if (error instanceof ApiError) return { kind: 'rejected', error };
    throw error;
  }
}

/** Re-fetch the active identity (`GET /api/identity`) with its five states. */
export function useIdentity(): { state: IdentityState; retry: () => void } {
  const { i18n } = useTranslation();
  const [state, setState] = useState<IdentityState>({ kind: 'verifying' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setState({ kind: 'verifying' });
    getJson<Identity>('/api/identity', controller.signal)
      .then((identity) => setState({ kind: 'authenticated', identity }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError) setState({ kind: 'rejected', error });
        else setState({ kind: 'rejected', error: new ApiError(0, 'OFFLINE', i18n.t('state.offlineTitle')) });
      });
    return () => controller.abort();
  }, [attempt, i18n.language]);
  return { state, retry: () => setAttempt((n) => n + 1) };
}
