// Drive the stubbed `matchMedia` (installed by dom.mjs): say which queries
// match and notify the components listening for changes.
export const NARROW_QUERY = '(max-width: 979.98px)';

interface MediaControl {
  set(query: string, matches: boolean): void;
}

export function setMediaQuery(query: string, matches: boolean): void {
  (globalThis as unknown as { __workbenchMedia: MediaControl }).__workbenchMedia.set(query, matches);
}
