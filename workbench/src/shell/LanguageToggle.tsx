import { useTranslation } from 'react-i18next';

import { changeLanguage, SUPPORTED_LANGUAGES } from '../i18n';
import { GlobeIcon } from './icons';

/** Switch language without reloading; the current one is marked with more than colour. */
export function LanguageToggle() {
  const { t, i18n } = useTranslation();
  const current = i18n.language === 'zh' ? 'zh' : 'en';
  const label = current === 'zh' ? t('shell.languageZh') : t('shell.languageEn');
  return (
    <div className="lang" role="group" aria-label={t('shell.switchLanguage')}>
      <span className="lang__icon" aria-hidden="true">
        <GlobeIcon />
      </span>
      <ul className="lang__list">
        {SUPPORTED_LANGUAGES.map((code) => {
          const name = code === 'zh' ? t('shell.languageZh') : t('shell.languageEn');
          const active = code === current;
          return (
            <li key={code}>
              <button
                type="button"
                className={`btn btn--text lang__item${active ? ' lang__item--active' : ''}`}
                onClick={() => changeLanguage(code)}
                aria-pressed={active}
                aria-label={`${t('shell.switchLanguage')}: ${name}`}
                lang={code}
              >
                {name}
                {active && <span className="visually-hidden"> ({t('shell.current')})</span>}
              </button>
            </li>
          );
        })}
      </ul>
      <span className="visually-hidden" aria-live="polite">
        {label}
      </span>
    </div>
  );
}
