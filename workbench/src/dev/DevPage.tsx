// The `#dev` debug entry (WP05 T028): one page that shows the three outcomes
// of the catalog contract — zero errors, hash mismatch, missing
// implementation — in a real browser. Reachable only through `#dev` (or
// `/dev`); never in the navigation. Every number in the card is sample data
// and says so (C-003): M0 has no real artifact.
import { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { getJson } from '../api/client';
import { builtInCatalog, hashPrefix, verifyCatalogHashes } from '../features/a2ui/catalog';
import { A2uiHost } from '../features/a2ui/host';
import { createProcessor } from '../features/a2ui/processor';
import { assertCatalogContract } from '../features/a2ui/registry';
import { createMarkdownPolicy } from '../features/a2ui/markdown';
import { handwrittenCard } from 'virtual:a2ui-samples';
import { PageFrame } from '../shell/PageFrame';
import { Empty, ErrorState, Forbidden, Loading, Offline } from '../shell/states';
import type { PageProps } from '../router';

const SAMPLE_MARKDOWN = [
  '原始 HTML：<script>alert("x")</script> 与 <b>粗体？</b>',
  '',
  '图片：![示例图片](https://example.invalid/pixel.png)',
  '',
  '链接：[示例链接](https://example.invalid/spec) 与 [相对链接](/spec)',
].join('\n');

type Remote = { catalogId: string; protocolVersion: string; sha256: string };
type FetchState<T> = { kind: 'loading' } | { kind: 'ready'; value: T } | { kind: 'error'; status: number; code: string };

type Verdict = { kind: 'same' } | { kind: 'mismatch'; local: string; remote: string; message: string };

function compare(local: Remote, remote: Remote): Verdict {
  try {
    verifyCatalogHashes(local, remote);
    return { kind: 'same' };
  } catch (error) {
    const mismatch = error as { local?: string; remote?: string; reason: string };
    return { kind: 'mismatch', local: mismatch.local ?? local.sha256, remote: mismatch.remote ?? remote.sha256, message: mismatch.reason };
  }
}

export default function DevPage({ forcedState }: PageProps) {
  const { t, i18n } = useTranslation();
  const [remote, setRemote] = useState<FetchState<Remote>>({ kind: 'loading' });
  const [attempt, setAttempt] = useState(0);
  // The demo buttons change only this in-memory copy — never a file, never the server.
  const [localHash, setLocalHash] = useState(builtInCatalog.sha256);
  useEffect(() => {
    const controller = new AbortController();
    setRemote({ kind: 'loading' });
    getJson<Remote>('/api/a2ui/catalog', controller.signal)
      .then((value) => setRemote({ kind: 'ready', value }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const api = error as { status?: number; code?: string };
        setRemote({ kind: 'error', status: api.status ?? 0, code: api.code ?? 'OFFLINE' });
      });
    return () => controller.abort();
  }, [attempt]);

  // The contract check runs once: a catalog entry nobody implements is an error, not a blank.
  const contractError = useMemo(() => {
    try {
      assertCatalogContract(builtInCatalog.catalog);
      return null;
    } catch (error) {
      return error as Error;
    }
  }, []);

  const verdict = remote.kind === 'ready' ? compare({ ...builtInCatalog, sha256: localHash }, remote.value) : null;
  const mayRender = remote.kind === 'ready' && verdict?.kind === 'same' && contractError === null;

  // One processor per thread (FR-072); the dev page owns one and feeds the handwritten card once.
  const made = useMemo(() => {
    if (!mayRender) return null;
    return createProcessor({
      local: {
        locale: i18n.language,
        onOpenEvidence: (ref) => void ref,
        copy: undefined,
      },
    });
  }, [mayRender, i18n.language]);
  useEffect(() => {
    if (!made) return;
    made.feed(handwrittenCard.messages);
    return () => made.dispose();
  }, [made]);
  const [errors, setErrors] = useState(() => made?.errors.counts() ?? { processor: 0, surface: 0, total: 0 });
  useEffect(() => {
    if (!made) return;
    const update = () => setErrors(made.errors.counts());
    update();
    return made.errors.subscribe(update);
  }, [made]);

  const flipLocal = () => {
    const first = localHash[0];
    setLocalHash((first === '0' ? '1' : '0') + localHash.slice(1));
  };
  const policy = useMemo(
    () => createMarkdownPolicy({ copyLabel: t('a2ui.copy') }),
    [t],
  );

  if (forcedState === 'loading') {
    return (
      <PageFrame title={t('dev.title')}>
        <Loading rows={4} />
      </PageFrame>
    );
  }
  if (forcedState === 'empty') {
    return (
      <PageFrame title={t('dev.title')}>
        <Empty kind="first" />
      </PageFrame>
    );
  }

  const statusBlock = () => {
    if (remote.kind === 'loading') return <Loading rows={3} label={t('dev.comparing')} />;
    if (remote.kind === 'error') {
      if (remote.status === 0) return <Offline onRetry={() => setAttempt((n) => n + 1)} />;
      if (remote.status === 403) return <Forbidden />;
      return (
        <ErrorState
          what={`GET /api/a2ui/catalog → ${remote.status} ${remote.code}`}
          next={t('common.retry')}
          code={remote.code}
          onRetry={() => setAttempt((n) => n + 1)}
        />
      );
    }
    const value = remote.value;
    return (
      <dl className="facts" data-m="catalog-status">
        <dt>{t('dev.catalogId')}</dt>
        <dd className="mono">{value.catalogId}</dd>
        <dt>{t('dev.protocolVersion')}</dt>
        <dd className="num">{value.protocolVersion}</dd>
        <dt>{t('dev.componentCount')}</dt>
        <dd className="num">{builtInCatalog.catalog.components.length}</dd>
        <dt>{t('dev.functionCount')}</dt>
        <dd className="num">{builtInCatalog.catalog.functions.length}</dd>
        <dt>{t('dev.localHash')}</dt>
        <dd className="mono" data-m="local-hash">
          {localHash}
        </dd>
        <dt>{t('dev.serverHash')}</dt>
        <dd className="mono" data-m="server-hash">
          {value.sha256}
        </dd>
        <dt>{t('dev.hashPrefix')}</dt>
        <dd className="mono" data-m="hash-prefix">
          {hashPrefix(localHash)}
          {verdict?.kind === 'same' ? '' : ` / ${hashPrefix(value.sha256)}`}
        </dd>
        <dt>{t('dev.verdict')}</dt>
        <dd data-m="verdict" data-verdict={verdict?.kind ?? 'pending'}>
          {verdict?.kind === 'same' ? (
            <span className="pill pill--positive">{t('dev.consistent')}</span>
          ) : (
            <span className="pill pill--negative">{t('dev.inconsistent')}</span>
          )}
        </dd>
      </dl>
    );
  };

  const refusal = () => {
    if (contractError) {
      return (
        <div className="state state--error" role="alert" data-m="refusal">
          <p className="state__title">{t('dev.contractFailed')}</p>
          <p className="state__help">{contractError.message}</p>
        </div>
      );
    }
    if (verdict?.kind === 'mismatch') {
      return (
        <div className="state state--error" role="alert" data-m="refusal">
          <p className="state__title">{t('dev.refused')}</p>
          <dl className="state__questions">
            <dt>{t('dev.localHash')}</dt>
            <dd className="mono">
              {hashPrefix(verdict.local)}…
            </dd>
            <dt>{t('dev.serverHash')}</dt>
            <dd className="mono">
              {hashPrefix(verdict.remote)}…
            </dd>
            <dt>{t('dev.why')}</dt>
            <dd>{verdict.message}</dd>
          </dl>
        </div>
      );
    }
    return null;
  };

  return (
    <PageFrame title={t('dev.title')} intro={t('dev.intro')} stamp={<span className="pill pill--neutral">{t('dev.sampleData')}</span>}>
      <section className="dev__block" aria-labelledby="dev-catalog">
        <h2 id="dev-catalog" className="dev__heading">
          {t('dev.catalogStatus')}
        </h2>
        {statusBlock()}
      </section>
      {refusal()}
      <section className="dev__block" aria-labelledby="dev-card">
        <h2 id="dev-card" className="dev__heading">
          {t('dev.cardSection')}
        </h2>
        {mayRender && made ? (
          <div className="dev__card" data-m="card">
            <A2uiHost processor={made.processor} channel={made.errors} copyLabel={t('a2ui.copy')} />
          </div>
        ) : (
          <p className="dev__empty" data-m="card-empty">
            {t('dev.cardRefused')}
          </p>
        )}
      </section>
      <section className="dev__block" aria-labelledby="dev-markdown">
        <h2 id="dev-markdown" className="dev__heading">
          {t('dev.markdownSection')}
        </h2>
        <p className="dev__help">{t('dev.markdownHelp')}</p>
        <div className="dev__markdown" data-m="markdown" dangerouslySetInnerHTML={{ __html: policy.render(SAMPLE_MARKDOWN) }} />
      </section>
      <section className="dev__block" aria-labelledby="dev-errors">
        <h2 id="dev-errors" className="dev__heading">
          {t('dev.errorsSection')}
        </h2>
        {errors.total === 0 ? (
          <p className="dev__zero" data-m="errors" data-errors="0">
            <span className="pill pill--positive">{t('dev.zero')}</span>{' '}
            {t('dev.processorErrors', { count: errors.processor })} · {t('dev.surfaceErrors', { count: errors.surface })}
          </p>
        ) : (
          <div className="state state--error" role="alert" data-m="errors" data-errors={errors.total}>
            <p className="state__title">
              {t('dev.processorErrors', { count: errors.processor })} · {t('dev.surfaceErrors', { count: errors.surface })}
            </p>
            <ul className="dev__error-list">
              {made?.errors.list().map((error, index) => (
                <li key={index}>
                  <span className="mono">{error.source}</span> {error.code}: {error.message}
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
      <section className="dev__block dev__tools" aria-labelledby="dev-tools">
        <h2 id="dev-tools" className="dev__heading">
          {t('dev.toolsSection')}
        </h2>
        <p className="dev__help">{t('dev.toolsHelp')}</p>
        <div className="dev__buttons">
          <button type="button" className="btn btn--secondary" onClick={flipLocal} data-m="flip">
            {t('dev.simulate')}
          </button>
          <button type="button" className="btn btn--secondary" onClick={() => setLocalHash(builtInCatalog.sha256)} data-m="restore">
            {t('dev.restore')}
          </button>
        </div>
      </section>
    </PageFrame>
  );
}
