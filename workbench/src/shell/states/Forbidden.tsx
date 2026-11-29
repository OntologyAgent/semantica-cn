import { useTranslation } from 'react-i18next';

/** No permission: its own copy and a way out — never a 404. */
export function Forbidden({ hostNotAllowed = false }: { hostNotAllowed?: boolean }) {
  const { t } = useTranslation();
  return (
    <div className="state state--forbidden" role="alert">
      <p className="state__title">
        {hostNotAllowed ? t('identity.forbiddenHost') : t('state.forbiddenTitle')}
      </p>
      <p className="state__help">
        {hostNotAllowed ? t('identity.forbiddenHostHelp') : t('state.forbiddenHelp')}
      </p>
    </div>
  );
}
