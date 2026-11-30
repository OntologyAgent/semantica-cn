// The admin shell: one collapsible navigation bar + content area + identity
// area + language switch. Every destination in the router is reachable;
// undelivered ones say so and never show sample data. Retreat order when
// space runs out: fold the navigation, then the side panel (CSS), then tables
// become two-line lists (CSS).
import { lazy, Suspense, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type PageProps, Link, matchRoute, navRoutes, routes, useLocation } from '../router';
import { clearActiveKey, switchIdentity, useKeys } from '../security/keys';
import { ErrorBoundary } from './ErrorBoundary';
import { LanguageToggle } from './LanguageToggle';
import { useIdentityName } from './identityName';
import { PageFrame } from './PageFrame';
import {
  ConsoleIcon,
  GovernanceIcon,
  MenuIcon,
  OntologyIcon,
  OverviewIcon,
  ProjectsIcon,
  QualityIcon,
  VersionsIcon,
} from './icons';
import { Loading, NotDelivered } from './states';

const icons = {
  'nav.overview': OverviewIcon,
  'nav.projects': ProjectsIcon,
  'nav.ontology': OntologyIcon,
  'nav.quality': QualityIcon,
  'nav.versions': VersionsIcon,
  'nav.console': ConsoleIcon,
  'nav.governance': GovernanceIcon,
} as const;

function IdentityArea() {
  const { t } = useTranslation();
  const { activeIdentityId, verified } = useKeys();
  const active = verified.find((identity) => identity.id === activeIdentityId) ?? null;
  const others = verified.filter((identity) => identity.id !== activeIdentityId);
  const activeName = useIdentityName(active?.display_name ?? '');
  return (
    <section className="identity" aria-labelledby="identity-title">
      <h2 id="identity-title" className="identity__title">
        {t('shell.identityTitle')}
      </h2>
      {active ? (
        <>
          <p className="identity__name" data-m="identity-name">
            {activeName}
            <span className="pill pill--neutral">{t('shell.current')}</span>
          </p>
          <dl className="identity__facts">
            <dt>{t('identity.roles')}</dt>
            <dd className="mono">{active.roles.join(', ')}</dd>
            <dt>{t('identity.assurance')}</dt>
            <dd>{t('identity.assuranceLocal')}</dd>
          </dl>
        </>
      ) : (
        <p className="identity__name">{t('shell.activeIdentity')}</p>
      )}
      {others.length > 0 ? (
        <ul className="identity__switch" aria-label={t('shell.verifiedThisSession')}>
          {others.map((identity) => (
            // The list re-renders on a language switch through the parent's useTranslation.
            <li key={identity.id}>
              <SwitchButton identity={identity} />
            </li>
          ))}
        </ul>
      ) : (
        <p className="identity__none">{t('shell.noOtherIdentities')}</p>
      )}
      <button type="button" className="btn btn--secondary identity__change" onClick={() => clearActiveKey()}>
        {t('shell.changeKey')}
      </button>
    </section>
  );
}

// One navigation bar with two states (the user's ruling of 2026-11-30):
// expanded — every row is "icon + name", undelivered ones carry their badge;
// collapsed — icons only, each still named for assistive technology. On a
// wide screen the person folds or unfolds it (retreat step 1); narrower than
// 980px it is folded by default and unfolds as a panel over the content.
function SwitchButton({ identity }: { identity: { id: string; display_name: string } }) {
  const { t } = useTranslation();
  const name = useIdentityName(identity.display_name);
  return (
    <button
      type="button"
      className="btn btn--text"
      onClick={() => switchIdentity(identity.id)}
      aria-label={t('shell.switchTo', { name })}
    >
      {t('shell.switchIdentity')}: {name}
    </button>
  );
}

function Sidebar({
  current,
  collapsed,
  drawer,
  onToggle,
}: {
  current: string;
  collapsed: boolean;
  drawer: boolean;
  onToggle: () => void;
}) {
  const { t } = useTranslation();
  return (
    <nav
      className={`sidebar${collapsed ? ' sidebar--folded' : ''}${drawer ? ' sidebar--drawer' : ''}`}
      aria-label={t('nav.sidebarLabel')}
      id={drawer ? undefined : 'sidebar'}
    >
      <button
        type="button"
        className="btn btn--icon sidebar__toggle"
        onClick={onToggle}
        aria-expanded={!collapsed}
        aria-controls="sidebar"
        aria-label={collapsed ? t('nav.expandSidebar') : t('nav.toggleSidebar')}
        title={collapsed ? t('nav.expandSidebar') : t('nav.toggleSidebar')}
      >
        <MenuIcon />
      </button>
      <ul className="sidebar__list">
        {navRoutes().map((route) => {
          const Icon = icons[route.labelKey as keyof typeof icons];
          const selected = current === route.path;
          const label = t(route.labelKey);
          return (
            <li key={route.path}>
              <Link
                to={route.path}
                className={`sidebar__item${selected ? ' sidebar__item--selected' : ''}`}
                // Folded rows are icon-only and need an explicit name; expanded
                // rows are named by their visible text (name + badge).
                label={collapsed ? label : undefined}
                current={selected}
                title={label}
                after={drawer ? onToggle : undefined}
              >
                <span className="sidebar__icon" aria-hidden="true">
                  <Icon />
                </span>
                <span className="sidebar__label">{label}</span>
                {!route.delivered && <span className="sidebar__badge">{t('nav.notDelivered')}</span>}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

function NotFound() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  return (
    <PageFrame title={t('shell.notFoundTitle')}>
      <div className="state state--not-found">
        <p className="state__help">{t('shell.notFoundBody', { path: pathname })}</p>
        <Link to="/" className="btn btn--secondary">
          {t('shell.notFoundAction')}
        </Link>
      </div>
    </PageFrame>
  );
}

const REVIEW_STATES = ['loading', 'error', 'empty', 'forbidden', 'offline', 'not-delivered'] as const;

/** State switches live in the footer and only appear with `#dev` or `#state=` in the address. */
function StateLinks({ present }: { present: boolean }) {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  if (!present) return null;
  return (
    <p className="footer__states" data-m="state-links">
      <span>{t('shell.devStates')}:</span>
      {REVIEW_STATES.map((state) => (
        <Link key={state} to={pathname} state={state} className="footer__state-link">
          {state}
        </Link>
      ))}
      <Link to={pathname} className="footer__state-link">
        clear
      </Link>
    </p>
  );
}

// One lazy component per delivered route, built once (a component created during
// render would remount the page on every render of the shell).
const pages = new Map<string, import('react').LazyExoticComponent<import('react').ComponentType<PageProps>>>();
for (const route of routes) {
  if (route.delivered && route.component) pages.set(route.path, lazy(route.component));
}

function Content() {
  const { t } = useTranslation();
  const { pathname, hash, state } = useLocation();
  const route = matchRoute(pathname);
  const Page = route ? pages.get(route.path) : undefined;
  // `#dev` opens the debug entry from any address (WP05 T028); the page's own
  // path is `/dev`. Neither is in the navigation.
  const Dev = pages.get('/dev');
  if (Dev && hash === 'dev' && route?.path !== '/dev') return <Dev forcedState={null} />;
  if (!route) return <NotFound />;
  // An undelivered module is still a screen: the noun h1, then the one-line state.
  if (!Page) {
    return (
      <PageFrame title={t(route.labelKey)}>
        <NotDelivered />
      </PageFrame>
    );
  }
  return <Page forcedState={state} />;
}

const NARROW = '(max-width: 979.98px)';

function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const list = window.matchMedia(query);
    const onChange = (event: MediaQueryListEvent) => setMatches(event.matches);
    list.addEventListener('change', onChange);
    return () => list.removeEventListener('change', onChange);
  }, [query]);
  return matches;
}

export function AppShell() {
  const { t } = useTranslation();
  const { pathname, hash } = useLocation();
  // Narrower than 980px the bar is folded by default and the button unfolds it
  // as a panel over the content; wider, the person folds or unfolds it in place.
  const narrow = useMediaQuery(NARROW);
  const [preference, setPreference] = useState<'expanded' | 'collapsed' | null>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!narrow) setOpen(false);
  }, [narrow]);
  const expanded = narrow ? open : preference !== 'collapsed';
  const devLinks = hash.startsWith('dev') || hash.startsWith('state=');
  return (
    <div className="shell">
      <a href="#main" className="skip-link">
        {t('nav.skipToContent')}
      </a>
      <header className="shell__top">
        <span className="shell__brand">{t('shell.appTitle')}</span>
        <LanguageToggle />
      </header>
      <div className="shell__body">
        <Sidebar
          current={pathname}
          collapsed={narrow || !expanded}
          drawer={false}
          onToggle={() => (narrow ? setOpen((value) => !value) : setPreference(expanded ? 'collapsed' : 'expanded'))}
        />
        {narrow && expanded && (
          <Sidebar current={pathname} collapsed={false} drawer onToggle={() => setOpen(false)} />
        )}
        <main id="main" className="content" tabIndex={-1}>
          <ErrorBoundary>
            <Suspense fallback={<Loading rows={4} />}>
              <Content />
            </Suspense>
          </ErrorBoundary>
        </main>
        <aside className="side" aria-label={t('shell.identityTitle')}>
          <IdentityArea />
        </aside>
      </div>
      <footer className="footer">
        <span className="footer__note">{t('shell.footerNote')}</span>
        <StateLinks present={devLinks} />
      </footer>
    </div>
  );
}
