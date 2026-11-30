// Test-side internationalization: the real initialisation (inlined resources,
// synchronous) plus a way to pin the language for assertions.
import i18next from '../../src/i18n';

export { i18next as i18n };
export type TestLanguage = 'en' | 'zh';

/** Pin the language for a test (the document's `lang` and title follow). */
export async function useLanguage(language: TestLanguage): Promise<void> {
  await i18next.changeLanguage(language);
}

/** Every leaf key of a resource, dotted (`shell.overviewTitle`). */
export function leafKeys(value: unknown, prefix = ''): string[] {
  if (typeof value === 'string') return [prefix];
  if (!value || typeof value !== 'object') return [];
  return Object.entries(value).flatMap(([key, child]) => leafKeys(child, prefix ? `${prefix}.${key}` : key));
}
