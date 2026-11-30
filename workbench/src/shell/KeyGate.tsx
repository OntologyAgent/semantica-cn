// The page a person sees before any key is set: one noun title, one
// password-type input (paste allowed), the screen's only solid button, and
// the errors that keep the input.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { enterWithKey } from '../api/identity';
import { ApiError, OfflineError } from '../api/client';
import { KeyIcon } from './icons';

type Attempt =
  | { kind: 'idle' }
  | { kind: 'verifying' }
  | { kind: 'rejected'; error: ApiError | OfflineError };

export function KeyGate() {
  const { t } = useTranslation();
  const [key, setKey] = useState('');
  const [attempt, setAttempt] = useState<Attempt>({ kind: 'idle' });

  async function submit(event: import('react').FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!key.trim() || attempt.kind === 'verifying') return;
    setAttempt({ kind: 'verifying' });
    try {
      const result = await enterWithKey(key.trim());
      if (result.kind === 'rejected') setAttempt({ kind: 'rejected', error: result.error });
      // 'authenticated': the key store re-renders the app as the shell.
    } catch (error) {
      if (error instanceof OfflineError) setAttempt({ kind: 'rejected', error });
      else throw error;
    }
  }

  const error = attempt.kind === 'rejected' ? attempt.error : null;
  let message: import('react').ReactNode = null;
  if (error instanceof OfflineError) {
    message = (
      <>
        <p className="keygate__error-title">{t('identity.offline')}</p>
        <p className="keygate__error-help">{t('identity.offlineHelp')}</p>
      </>
    );
  } else if (error instanceof ApiError) {
    if (error.identityNotConfigured) {
      message = (
        <>
          <p className="keygate__error-title">{t('identity.notConfigured')}</p>
          <p className="keygate__error-help">{t('identity.notConfiguredHelp')}</p>
        </>
      );
    } else if (error.hostNotAllowed) {
      message = (
        <>
          <p className="keygate__error-title">{t('identity.forbiddenHost')}</p>
          <p className="keygate__error-help">{t('identity.forbiddenHostHelp')}</p>
        </>
      );
    } else if (error.status === 403) {
      message = (
        <>
          <p className="keygate__error-title">{t('identity.forbiddenRole')}</p>
          <p className="keygate__error-help">{t('identity.forbiddenRoleHelp')}</p>
        </>
      );
    } else {
      message = (
        <>
          <p className="keygate__error-title">{t('identity.invalid')}</p>
          <p className="keygate__error-help">{t('identity.invalidHelp')}</p>
        </>
      );
    }
  }

  return (
    <main className="keygate" aria-labelledby="keygate-title">
      <form className="keygate__form" onSubmit={submit} noValidate>
        <span className="keygate__icon">
          <KeyIcon />
        </span>
        <h1 id="keygate-title" className="keygate__title">
          {t('identity.title')}
        </h1>
        <p className="keygate__hint">{t('identity.hint')}</p>
        <label className="keygate__label" htmlFor="keygate-key">
          {t('identity.label')}
        </label>
        <input
          id="keygate-key"
          className={`input keygate__input${message ? ' input--error' : ''}`}
          type="password"
          name="apikey"
          autoComplete="off"
          spellCheck={false}
          autoCapitalize="none"
          value={key}
          onChange={(event) => {
            setKey(event.target.value);
            if (attempt.kind === 'rejected') setAttempt({ kind: 'idle' });
          }}
          aria-invalid={message !== null}
          aria-describedby={message ? 'keygate-error' : undefined}
          disabled={attempt.kind === 'verifying'}
        />
        <div className="keygate__error" id="keygate-error" role="alert" aria-live="assertive">
          {message}
        </div>
        <button type="submit" className="btn btn--primary keygate__submit" disabled={!key.trim() || attempt.kind === 'verifying'}>
          {attempt.kind === 'verifying' ? t('identity.verifying') : t('identity.submit')}
        </button>
      </form>
    </main>
  );
}
