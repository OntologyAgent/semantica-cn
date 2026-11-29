// The admin shell: icon rail (modules) + light sidebar (the pages of the
// current module) + content area + identity area + language switch. Every
// destination in the router is reachable; undelivered ones say so and never
// show sample data. Retreat order when space runs out: fold the sidebar, then
// the side panel (CSS), then tables become two-line lists (CSS).
import { lazy, Suspense, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type PageProps, Link, matchRoute, routes, useLocation } from '../router';
import { clearActiveKey, switchIdentity, useKeys } from '../security/keys';
import { ErrorBoundary } from './ErrorBoundary';
import { LanguageToggle } from './LanguageToggle';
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
  return (
    <section className="identity" aria-labelledby="identity-title">
      <h2 id="identity-title" className="identity__title">
        {t('shell.identityTitle')}
      </h2>
      {active ? (
        <>
          <p className="identity__name" data-m="identity-name">
            {active.display_name}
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
            <li key={identity.id}>
              <button
                type="button"
                className="btn btn--text"
                onClick={() => switchIdentity(identity.id)}
                aria-label={t('shell.switchTo', { name: identity.display_name })}
              >
                {t('shell.switchIdentity')}: {identity.display_name}
              </button>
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

function Rail({ current }: { current: string }) {
  const { t } = useTranslation();
  return (
    <nav className="rail" aria-label={t('nav.railLabel')}>
      <ul className="rail__list">
        {routes.map((route) => {
          const Icon = icons[route.labelKey];
          const label = t(route.labelKey);
          const selected = current === route.path;
          return (
            <li key={route.path}>
              <Link
                to={route.path}
                className={`rail__item${selected ? ' rail__item--selected' : ''}`}
                label={label}
                current={selected}
                title={label}
              >
                <Icon />
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

// The sidebar is the labelled list of every destination: undelivered ones carry
// their badge here. The rail is the same modules as icons, so they stay
// reachable when the sidebar is folded. Grouped by module once one has pages.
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
      className={`sidebar${collapsed && !drawer ? ' sidebar--folded' : ''}${drawer ? ' sidebar--drawer' : ''}`}
      aria-label={t('nav.sidebarLabel')}
      id="sidebar"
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
      {!collapsed && (
        <ul className="sidebar__list">
          {routes.map((route) => {
            const selected = current === route.path;
            const label = t(route.labelKey);
            return (
              <li key={route.path}>
                <Link
                  to={route.path}
                  className={`sidebar__item${selected ? ' sidebar__item--selected' : ''}`}
                  current={selected}
                  title={label}
                  after={drawer ? onToggle : undefined}
                >
                  <span className="sidebar__label">{label}</span>
                  {!route.delivered && <span className="sidebar__badge">{t('nav.notDelivered')}</span>}
                </Link>
              </li>
            );
          })}
        </ul>
      )}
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
  const { pathname, state } = useLocation();
  const route = matchRoute(pathname);
  const Page = route ? pages.get(route.path) : undefined;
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
  // Narrower than 980px the sidebar starts folded (the rail stays, with its
  // accessible names); the menu button opens it as a drawer. Wider, the person
  // may fold or unfold it (retreat step 1).
  // Narrower than 980px the sidebar is folded by the stylesheet itself and the
  // menu button opens it as a drawer (CSS keeps it folded even before React
  // hears of a resize, so a live resize never flashes a wide sidebar). Wider,
  // the person may fold or unfold it (retreat step 1).
  const narrow = useMediaQuery(NARROW);
  const [folded, setFolded] = useState(false);
  const [drawer, setDrawer] = useState(false);
  useEffect(() => {
    if (!narrow) setDrawer(false);
  }, [narrow]);
  const collapsed = narrow ? !drawer : folded;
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
        <Rail current={pathname} />
        <Sidebar
          current={pathname}
          collapsed={collapsed}
          drawer={narrow && drawer}
          onToggle={() => (narrow ? setDrawer((value) => !value) : setFolded((value) => !value))}
        />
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
