// The key gate's one call: `GET /api/identity` with the candidate key. On
// success the key becomes the active one and the app renders the shell.
import { ApiError, requestWithKey } from './client';
import { type Identity, rememberIdentity } from '../security/keys';

export type { Identity };

/** The server's view of who a candidate key belongs to. */
export async function verifyKey(key: string, signal?: AbortSignal): Promise<Identity> {
  const response = await requestWithKey(key, '/api/identity', { headers: { Accept: 'application/json' }, signal });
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
