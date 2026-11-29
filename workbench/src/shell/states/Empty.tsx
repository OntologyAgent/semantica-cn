import { useTranslation } from 'react-i18next';

export type EmptyKind = 'first' | 'no-results' | 'cleared';

/** The three empty states; an error is never folded into one of them. */
export function Empty({ kind = 'first', title, help }: { kind?: EmptyKind; title?: string; help?: string }) {
  const { t } = useTranslation();
  const defaults = {
    first: [t('state.emptyFirst'), t('state.emptyFirstHelp')],
    'no-results': [t('state.emptyNoResults'), t('state.emptyNoResultsHelp')],
    cleared: [t('state.emptyCleared'), t('state.emptyClearedHelp')],
  } as const;
  const [defaultTitle, defaultHelp] = defaults[kind];
  return (
    <div className="state state--empty">
      <p className="state__title">{title ?? defaultTitle}</p>
      <p className="state__help">{help ?? defaultHelp}</p>
    </div>
  );
}
