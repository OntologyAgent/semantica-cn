// Both halves of Explorer's approach, so that a missing or extra key fails the
// build instead of showing up as a raw key name on screen:
//   1. `satisfies` below ties zh to en (no missing key, no extra key);
//   2. types.d.ts augments i18next so a misspelled `t('…')` does not compile.
import i18next from 'i18next';
import { initReactI18next } from 'react-i18next';

import en from './en.json';
import zh from './zh.json';

export const SUPPORTED_LANGUAGES = ['en', 'zh'] as const;
export type SupportedLanguage = (typeof SUPPORTED_LANGUAGES)[number];

/** The only thing the workbench ever keeps in local storage: the language choice. */
export const LANGUAGE_STORAGE_KEY = 'semantica.workbench.lang';

/** For every key of Z: `string` where E has a string, the same check one level
 * down where E has an object, `never` where E lacks the key. */
type SameShape<Z, E> = {
  [K in keyof Z]: K extends keyof E ? (E[K] extends string ? string : SameShape<Z[K], E[K]>) : never;
};

const resources = {
  en: { translation: en.translation },
  zh: {
    // zh must not miss any en key (`satisfies typeof en.translation`) and must
    // not introduce keys absent from en (an unknown key becomes `never`).
    translation: zh.translation satisfies SameShape<
      typeof zh.translation,
      typeof en.translation
    > satisfies typeof en.translation,
  },
} as const;

function isSupportedLanguage(value: unknown): value is SupportedLanguage {
  return value === 'en' || value === 'zh';
}

function readStoredLanguage(): string | null {
  try {
    return window.localStorage.getItem(LANGUAGE_STORAGE_KEY);
  } catch {
    // Private mode or blocked storage counts as a miss for this step.
    return null;
  }
}

/**
 * Resolve the initial language, first hit wins:
 * 1. URL `?lang=` (`en` | `zh`, for e2e and deep links)
 * 2. `localStorage['semantica.workbench.lang']`
 * 3. `navigator.language` starting with `zh`
 * 4. `en`
 * Any step that throws counts as a miss.
 */
export function resolveInitialLanguage(): SupportedLanguage {
  try {
    const param = new URLSearchParams(window.location.search).get('lang');
    if (isSupportedLanguage(param)) {
      return param;
    }
  } catch {
    // fall through
  }
  try {
    const stored = readStoredLanguage();
    if (isSupportedLanguage(stored)) {
      return stored;
    }
  } catch {
    // fall through
  }
  try {
    if (typeof navigator !== 'undefined' && navigator.language?.toLowerCase().startsWith('zh')) {
      return 'zh';
    }
  } catch {
    // fall through
  }
  return 'en';
}

/** Keep `<html lang>` and `document.title` in step with the active language. */
export function syncDocumentLanguage(language: string | undefined): void {
  const active = language ?? i18next.language;
  if (active === 'zh') {
    document.documentElement.lang = 'zh-CN';
    document.title = 'Semantica 本体建模工作台';
  } else {
    document.documentElement.lang = 'en';
    document.title = 'Semantica Ontology Workbench';
  }
}

/** Switch language and remember the choice — the one permitted storage write. */
export function changeLanguage(language: SupportedLanguage): void {
  void i18next.changeLanguage(language);
  try {
    window.localStorage.setItem(LANGUAGE_STORAGE_KEY, language);
  } catch {
    // Not remembering is acceptable; the switch itself already happened.
  }
}

// `lng` is passed explicitly so the first render already uses the resolved
// language (no fallback flash). Resources are inlined: init completes at once.
void i18next.use(initReactI18next).init({
  resources,
  lng: resolveInitialLanguage(),
  fallbackLng: 'en',
  interpolation: { escapeValue: false },
  react: { useSuspense: false },
});

i18next.on('languageChanged', syncDocumentLanguage);
syncDocumentLanguage(i18next.language);

export default i18next;
