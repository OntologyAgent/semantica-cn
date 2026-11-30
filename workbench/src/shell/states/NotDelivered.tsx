import { useTranslation } from 'react-i18next';

/** A registered destination whose page a later work package delivers: one line, no sample data. */
export function NotDelivered() {
  const { t } = useTranslation();
  return (
    <div className="state state--not-delivered">
      <p className="state__title">{t('state.notDeliveredTitle')}</p>
      <p className="state__help">{t('state.notDeliveredHelp')}</p>
    </div>
  );
}
