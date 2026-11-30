// The key lives in this module's memory and nowhere else: never in the
// address, localStorage, sessionStorage, a cookie, IndexedDB, a log line, a
// thrown error or its `cause`. A reload forgets it by construction.
//
// "Switching identity" means using another key. Identities verified during
// this session may be switched between without typing their key again; that
// too is memory only.
import { useSyncExternalStore } from 'react';

export interface Identity {
  id: string;
  display_name: string;
  roles: string[];
  assurance: 'local';
}

interface VerifiedIdentity {
  identity: Identity;
  key: string;
}

export type KeysEvent = 'changed' | 'unauthorized';

interface Snapshot {
  /** Whether a key is set — never the key itself. */
  hasKey: boolean;
  activeIdentityId: string | null;
  verified: readonly Identity[];
}

let activeKey: string | null = null;
let activeIdentityId: string | null = null;
const verified = new Map<string, VerifiedIdentity>();
const listeners = new Set<() => void>();
const eventListeners = new Set<(event: KeysEvent) => void>();

function snapshot(): Snapshot {
  return {
    hasKey: activeKey !== null,
    activeIdentityId,
    verified: [...verified.values()].map((entry) => entry.identity),
  };
}

function emit(event: KeysEvent): void {
  for (const listener of listeners) listener();
  for (const listener of eventListeners) listener(event);
}

/** Store the key the user typed. Nothing else is remembered. */
export function setActiveKey(key: string): void {
  activeKey = key;
  activeIdentityId = null;
  emit('changed');
}

/** The key for the next request, or null when none is set. */
export function getActiveKey(): string | null {
  return activeKey;
}

/** Forget the key (and with it the active identity). Verified identities stay switchable. */
export function clearActiveKey(): void {
  if (activeKey === null) return;
  activeKey = null;
  activeIdentityId = null;
  emit('changed');
}

/** Remember an identity whose key was verified in this session. */
export function rememberIdentity(identity: Identity, key: string): void {
  verified.set(identity.id, { identity, key });
  activeKey = key;
  activeIdentityId = identity.id;
  emit('changed');
}

/** Switch to an identity verified earlier in this session; false when there is none. */
export function switchIdentity(id: string): boolean {
  const entry = verified.get(id);
  if (!entry) return false;
  activeKey = entry.key;
  activeIdentityId = entry.identity.id;
  emit('changed');
  return true;
}

export function getActiveIdentity(): Identity | null {
  return activeIdentityId ? (verified.get(activeIdentityId)?.identity ?? null) : null;
}

export function listVerifiedIdentities(): readonly Identity[] {
  return [...verified.values()].map((entry) => entry.identity);
}

/** The server rejected the key: forget it and tell the shell. */
export function reportUnauthorized(): void {
  activeKey = null;
  activeIdentityId = null;
  emit('unauthorized');
}

export function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function subscribeEvents(listener: (event: KeysEvent) => void): () => void {
  eventListeners.add(listener);
  return () => {
    eventListeners.delete(listener);
  };
}

let cached: Snapshot = snapshot();

/** React binding: re-renders when the key or the active identity changes. */
export function useKeys(): Snapshot {
  return useSyncExternalStore(subscribe, () => {
    const next = snapshot();
    const same =
      cached !== null &&
      cached.hasKey === next.hasKey &&
      cached.activeIdentityId === next.activeIdentityId &&
      cached.verified.length === next.verified.length &&
      cached.verified.every((identity, index) => identity.id === next.verified[index]?.id);
    if (same) return cached;
    return (cached = next);
  });
}
