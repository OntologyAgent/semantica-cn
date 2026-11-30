// The startup comparison (contracts/a2ui-catalog.md §定位): the hash built
// into the frontend versus the one the server serves. A difference means the
// two sides read different catalog files; the app refuses to render.
import { sha256, catalog } from 'virtual:a2ui-catalog';

export interface RemoteCatalog {
  catalogId: string;
  protocolVersion: string;
  sha256: string;
}

/** What the build embedded: the merged catalog plus the identity and hash the server must echo. */
export const builtInCatalog = {
  catalog,
  catalogId: catalog.catalogId,
  protocolVersion: catalog.protocolVersion,
  sha256,
};

/** The i18n keys a catalog mismatch is reported under (both language resources carry them). */
export type CatalogMismatchKey =
  | 'a2ui.error.catalogIdMismatch'
  | 'a2ui.error.versionMismatch'
  | 'a2ui.error.hashShape'
  | 'a2ui.error.hashMismatch';

export class CatalogMismatchError extends Error {
  readonly local: string;
  readonly remote: string;
  /** The reason as a key into the language resources; the page shows the hashes separately. */
  readonly reasonKey: CatalogMismatchKey;

  constructor(local: string, remote: string, reasonKey: CatalogMismatchKey) {
    super(`${reasonKey} (built-in ${local}, server ${remote})`);
    this.name = 'CatalogMismatchError';
    this.local = local;
    this.remote = remote;
    this.reasonKey = reasonKey;
  }
}

/** Throws `CatalogMismatchError` naming both hashes unless the two catalogs are the same. */
export function verifyCatalogHashes(local: RemoteCatalog, remote: RemoteCatalog): void {
  if (local.catalogId !== remote.catalogId) {
    throw new CatalogMismatchError(local.catalogId, remote.catalogId, 'a2ui.error.catalogIdMismatch');
  }
  if (local.protocolVersion !== remote.protocolVersion || remote.protocolVersion !== '1.0') {
    throw new CatalogMismatchError(local.protocolVersion, remote.protocolVersion, 'a2ui.error.versionMismatch');
  }
  if (!/^[0-9a-f]{64}$/.test(remote.sha256)) {
    throw new CatalogMismatchError(local.sha256, remote.sha256, 'a2ui.error.hashShape');
  }
  if (local.sha256 !== remote.sha256) {
    throw new CatalogMismatchError(local.sha256, remote.sha256, 'a2ui.error.hashMismatch');
  }
}

export function hashPrefix(value: string): string {
  return value.slice(0, 12);
}
