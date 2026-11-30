// The shell's landing page: only facts the server reports right now — the
// identity behind the key and which capabilities /api/health lists — nothing
// sample. Five states for each fetching block; `#state=` forces one for review.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ApiError, getJson } from '../api/client';
import { type Identity, useKeys } from '../security/keys';
import { PageFrame } from './PageFrame';
import { useIdentityName } from './identityName';
import { Empty, ErrorState, Forbidden, Loading, NotDelivered, Offline } from './states';

interface Health {
  status: 'ok' | 'degraded';
  capabilities: { serialization?: boolean; shacl?: boolean };
  identity_configured?: boolean;
  frontend_present?: boolean;
  decision_model?: boolean;
}

type FetchState<T> =
  | { kind: 'loading' }
  | { kind: 'ready'; value: T; at: string }
  | { kind: 'error'; error: ApiError; lastOk: string | null };

// Fetching block with its five states. A language switch does not refetch:
// the data does not depend on the language, the copy is chosen at render time.
function useFetch<T>(path: string): [FetchState<T>, () => void] {
  const [state, setState] = useState<FetchState<T>>({ kind: 'loading' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setState({ kind: 'loading' });
    getJson<T>(path, controller.signal)
      .then((value) => setState({ kind: 'ready', value, at: new Date().toISOString() }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        // Not an ApiError means the server could not be reached at all (status 0 → Offline).
        if (error instanceof ApiError) setState({ kind: 'error', error, lastOk: null });
        else setState({ kind: 'error', error: new ApiError(0, 'OFFLINE', ''), lastOk: null });
      });
    return () => controller.abort();
  }, [path, attempt]);
  return [state, () => setAttempt((n) => n + 1)];
}

export default OverviewPage;

/** The current identity's name in the interface language (presets follow the language). */
function IdentityFactName({ name }: { name: string }) {
  const localizedName = useIdentityName(name);
  return <>{localizedName || '—'}</>;
}

function OverviewPage({ forcedState }: { forcedState: string | null }) {
  const { t, i18n } = useTranslation();
  const { activeIdentityId, verified } = useKeys();
  const active = verified.find((identity) => identity.id === activeIdentityId) ?? null;
  const [health, retryHealth] = useFetch<Health>('/api/health');
  const [identity, retryIdentity] = useFetch<Identity>('/api/identity');

  if (forcedState === 'loading') {
    return (
      <PageFrame title={t('shell.overviewTitle')}>
        <Loading rows={4} />
      </PageFrame>
    );
  }
  if (forcedState === 'error') {
    return (
      <PageFrame title={t('shell.overviewTitle')}>
        <ErrorState
          what="GET /api/health → 500 INTERNAL_ERROR"
          why={t('shell.fatalBody')}
          next={t('common.retry')}
          code="INTERNAL_ERROR"
          lastOk={null}
        />
      </PageFrame>
    );
  }
  if (forcedState === 'empty') {
    return (
      <PageFrame title={t('shell.overviewTitle')}>
        <Empty kind="first" />
      </PageFrame>
    );
  }
  if (forcedState === 'forbidden') {
    return (
      <PageFrame title={t('shell.overviewTitle')}>
        <Forbidden />
      </PageFrame>
    );
  }
  if (forcedState === 'offline') {
    return (
      <PageFrame title={t('shell.overviewTitle')}>
        <Offline />
      </PageFrame>
    );
  }
  if (forcedState === 'not-delivered') {
    return (
      <PageFrame title={t('shell.overviewTitle')}>
        <NotDelivered />
      </PageFrame>
    );
  }

  const identityBlock = () => {
    if (identity.kind === 'loading') return <Loading rows={2} />;
    if (identity.kind === 'error') {
      if (identity.error.status === 0) return <Offline onRetry={retryIdentity} />;
      if (identity.error.status === 403) return <Forbidden hostNotAllowed={identity.error.hostNotAllowed} />;
      return (
        <ErrorState
          what={`GET /api/identity → ${identity.error.status} ${identity.error.code}`}
          why={identity.error.message}
          next={t('common.retry')}
          code={identity.error.code}
          onRetry={retryIdentity}
        />
      );
    }
    const who = identity.value;
    return (
      <dl className="facts" data-m="identity-facts">
        <dt>{t('shell.activeIdentity')}</dt>
        <dd>
          <IdentityFactName name={who.display_name || active?.display_name || ''} />
        </dd>
        <dt>{t('identity.roles')}</dt>
        <dd className="mono">{who.roles.length ? who.roles.join(', ') : '—'}</dd>
        <dt>{t('identity.assurance')}</dt>
        <dd>{who.assurance === 'local' ? t('identity.assuranceLocal') : who.assurance}</dd>
      </dl>
    );
  };

  const healthBlock = () => {
    if (health.kind === 'loading') return <Loading rows={5} />;
    if (health.kind === 'error') {
      if (health.error.status === 0) return <Offline onRetry={retryHealth} />;
      return (
        <ErrorState
          what={`GET /api/health → ${health.error.status} ${health.error.code}`}
          why={health.error.message}
          next={t('common.retry')}
          code={health.error.code}
          onRetry={retryHealth}
        />
      );
    }
    const value = health.value;
    const capabilities: { key: string; label: string; on: boolean | undefined }[] = [
      { key: 'serialization', label: t('shell.capabilitySerialization'), on: value.capabilities?.serialization },
      { key: 'shacl', label: t('shell.capabilityShacl'), on: value.capabilities?.shacl },
      { key: 'decision_model', label: t('shell.capabilityDecisionModel'), on: value.decision_model },
      { key: 'identity', label: t('shell.capabilityIdentity'), on: value.identity_configured },
      { key: 'frontend', label: t('shell.capabilityFrontend'), on: value.frontend_present },
    ];
    return (
      <>
        <p className="facts__status" data-m="health-status">
          {t('shell.healthTitle')}: {value.status === 'ok' ? t('shell.statusOk') : t('shell.statusDegraded')}
        </p>
        <table className="table" data-m="capabilities">
          <caption className="visually-hidden">{t('shell.capabilitiesTitle')}</caption>
          <thead>
            <tr>
              <th scope="col">{t('shell.capability')}</th>
              <th scope="col">{t('shell.status')}</th>
            </tr>
          </thead>
          <tbody>
            {capabilities.map((capability) => (
              <tr key={capability.key} data-state={capability.on === true ? 'available' : 'unavailable'}>
                <th scope="row">{capability.label}</th>
                <td>
                  <span className={`pill ${capability.on === true ? 'pill--positive' : 'pill--neutral'}`}>
                    {capability.on === true ? t('shell.available') : t('shell.unavailable')}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </>
    );
  };

  const stampNode =
    health.kind === 'ready' ? (
      <span className="page__stamp num">
        {t('shell.lastChecked', { time: new Date(health.at).toLocaleTimeString(i18n.language) })}
      </span>
    ) : null;

  return (
    <PageFrame title={t('shell.overviewTitle')} intro={t('shell.overviewIntro')} stamp={stampNode}>
      <section className="overview__block" aria-labelledby="overview-identity">
        <h2 id="overview-identity" className="overview__heading">
          {t('shell.identityTitle')}
        </h2>
        {identityBlock()}
      </section>
      <section className="overview__block" aria-labelledby="overview-health">
        <h2 id="overview-health" className="overview__heading">
          {t('shell.healthTitle')}
        </h2>
        {healthBlock()}
      </section>
    </PageFrame>
  );
}
