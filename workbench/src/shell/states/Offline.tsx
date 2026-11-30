import { useTranslation } from 'react-i18next';

export function Offline({ onRetry }: { onRetry?: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="state state--offline" role="alert">
      <p className="state__title">{t('state.offlineTitle')}</p>
      <p className="state__help">{t('state.offlineHelp')}</p>
      {onRetry && (
        <button type="button" className="btn btn--secondary" onClick={onRetry}>
          {t('common.retry')}
        </button>
      )}
    </div>
  );
}
