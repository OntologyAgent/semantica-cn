import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

/**
 * Loading ladder: nothing for 300ms, a light line until 2s, then bars the size
 * of the content. No spinner that could spin forever.
 */
export function Loading({ rows = 3, label }: { rows?: number; label?: string }) {
  const { t } = useTranslation();
  const [stage, setStage] = useState<'silent' | 'light' | 'skeleton' | 'slow'>('silent');
  useEffect(() => {
    const timers = [
      window.setTimeout(() => setStage('light'), 300),
      window.setTimeout(() => setStage('skeleton'), 2000),
      window.setTimeout(() => setStage('slow'), 10000),
    ];
    return () => {
      for (const timer of timers) window.clearTimeout(timer);
    };
  }, []);
  if (stage === 'silent') return null;
  const text = label ?? t('state.loading');
  return (
    <div className={`state state--loading state--loading-${stage}`} role="status" aria-live="polite">
      <span className="visually-hidden">{stage === 'slow' ? t('state.loadingSlow') : text}</span>
      {stage === 'light' && <span className="state__light" aria-hidden="true" />}
      {stage !== 'light' && (
        <div className="state__skeleton" aria-hidden="true">
          {Array.from({ length: rows }, (_, index) => (
            <span key={index} className="state__bar" />
          ))}
        </div>
      )}
    </div>
  );
}
