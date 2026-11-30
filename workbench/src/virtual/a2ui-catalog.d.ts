// The catalog merged and hashed at build time by vite.config.ts (virtual module).
declare module 'virtual:a2ui-catalog' {
  export const catalog: import('../../scripts/support/a2ui-catalog').MergedCatalog;
  export const sha256: string;
}

declare module 'virtual:a2ui-samples' {
  export const handwrittenCard: { description: string; surfaceId: string; messages: unknown[] };
}
