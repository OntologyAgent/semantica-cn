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

export class CatalogMismatchError extends Error {
  readonly local: string;
  readonly remote: string;
  /** The human reason without the hashes (the page shows the hashes separately). */
  readonly reason: string;

  constructor(local: string, remote: string, detail: string) {
    super(`${detail} (built-in ${local}, server ${remote})`);
    this.name = 'CatalogMismatchError';
    this.local = local;
    this.remote = remote;
    this.reason = detail;
  }
}

/** Throws `CatalogMismatchError` naming both hashes unless the two catalogs are the same. */
export function verifyCatalogHashes(local: RemoteCatalog, remote: RemoteCatalog): void {
  if (local.catalogId !== remote.catalogId) {
    throw new CatalogMismatchError(local.catalogId, remote.catalogId, '目录标识不一致');
  }
  if (local.protocolVersion !== remote.protocolVersion || remote.protocolVersion !== '1.0') {
    throw new CatalogMismatchError(local.protocolVersion, remote.protocolVersion, '协议版本不一致');
  }
  if (!/^[0-9a-f]{64}$/.test(remote.sha256)) {
    throw new CatalogMismatchError(local.sha256, remote.sha256, '服务端目录哈希格式不对');
  }
  if (local.sha256 !== remote.sha256) {
    throw new CatalogMismatchError(local.sha256, remote.sha256, '目录哈希不一致');
  }
}

export function hashPrefix(value: string): string {
  return value.slice(0, 12);
}
