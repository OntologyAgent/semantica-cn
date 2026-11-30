export declare const CATALOG_ID: string;
export declare const PROTOCOL_VERSION: "1.0";
export declare const BASIC_CATALOG_ID: string;
export declare const MAX_SAFE_INTEGER: number;
export declare const REPO_ROOT: string;
export declare class CatalogError extends Error {
  constructor(message: string);
}
export interface MergedCatalog {
  catalogId: string;
  protocolVersion: string;
  components: Array<{ name: string } & Record<string, unknown>>;
  functions: Array<{ name: string } & Record<string, unknown>>;
  messages: Record<string, { en: string; zh: string }>;
}
export declare function defaultPackageDir(): string;
export declare function mergeDocuments(documents: ReadonlyArray<readonly [string, unknown]>): MergedCatalog;
export declare function checkJsonValue(where: string, value: unknown): void;
export declare function assertIntegerNumberTokens(text: string, where: string): void;
export declare function canonicalJson(value: unknown): Buffer;
export declare function sha256Hex(bytes: Uint8Array): string;
export declare function catalogSha256(merged: MergedCatalog): string;
export declare function readCatalogFiles(packageDir?: string): Array<[string, unknown]>;
export declare function buildCatalog(packageDir?: string): { merged: MergedCatalog; sha256: string };
