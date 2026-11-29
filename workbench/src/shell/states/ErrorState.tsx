import { useTranslation } from 'react-i18next';

export interface ErrorStateProps {
  /** What happened, in one line. */
  what: string;
  /** Why, when the server said so. */
  why?: string;
  /** What the person can do next. */
  next?: string;
  /** Code from the server's error shape, shown for the person to quote. */
  code?: string;
  /** ISO time of the last good state, if the page knows it. */
  lastOk?: string | null;
  onRetry?: () => void;
}

/** The three questions, a retry, and the last known-good time. */
export function ErrorState({ what, why, next, code, lastOk, onRetry }: ErrorStateProps) {
  const { t, i18n } = useTranslation();
  return (
    <div className="state state--error" role="alert">
      <p className="state__title">{t('state.errorTitle')}</p>
      <dl className="state__questions">
        <dt>{t('state.errorWhat')}</dt>
        <dd>{what}</dd>
        {why && (
          <>
            <dt>{t('state.errorWhy')}</dt>
            <dd>{why}</dd>
          </>
        )}
        {next && (
          <>
            <dt>{t('state.errorNext')}</dt>
            <dd>{next}</dd>
          </>
        )}
        <dt>{t('state.errorLastOk', { time: '' }).replace(/[:：]\s*$/, '')}</dt>
        <dd>
          {lastOk
            ? new Intl.DateTimeFormat(i18n.language, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(lastOk))
            : t('common.never')}
        </dd>
      </dl>
      {code && <p className="state__code mono">{code}</p>}
      {onRetry && (
        <button type="button" className="btn btn--secondary" onClick={onRetry}>
          {t('common.retry')}
        </button>
      )}
    </div>
  );
}
