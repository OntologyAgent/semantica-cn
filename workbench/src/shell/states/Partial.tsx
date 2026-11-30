import { useTranslation } from 'react-i18next';

/** Part of the block loaded; the marked part did not. */
export function Partial({ children }: { children?: import('react').ReactNode }) {
  const { t } = useTranslation();
  return (
    <div className="state state--partial">
      <p className="state__title">{t('state.partialTitle')}</p>
      <p className="state__help">{t('state.partialHelp')}</p>
      {children}
    </div>
  );
}
