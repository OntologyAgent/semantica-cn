// Hand-written route table — no router dependency. Later work packages add
// their pages under src/features/<domain>/ and register them here; the shell
// owns everything else (navigation, the unknown-page state, state hashes).
import { useEffect, useState } from 'react';

/** Every page accepts the shell's forced state (`#state=…`) so states can be reviewed by address. */
export interface PageProps {
  forcedState: string | null;
}

export interface RouteEntry {
  /** Path segment; `/` is the landing page. */
  path: string;
  /** Whether the destination appears in the sidebar. */
  nav: boolean;
  /** Opened through `#dev` on any address (the debug entry); never in the navigation. */
  devHash?: true;
  /** i18n key of the label (a `nav.*` key). */
  labelKey: 'nav.overview' | 'nav.projects' | 'nav.ontology' | 'nav.quality' | 'nav.versions' | 'nav.console' | 'nav.governance' | 'nav.dev';
  /** A registered but undelivered module shows the shell's NotDelivered state. */
  delivered: boolean;
  /** Lazy-loaded page component; absent for undelivered modules. */
  component?: () => Promise<{ default: import('react').ComponentType<PageProps> }>;
}

export const routes: RouteEntry[] = [
  {
    path: '/',
    nav: true,
    labelKey: 'nav.overview',
    delivered: true,
    component: () => import('./shell/OverviewPage'),
  },
  { path: '/projects', nav: true, labelKey: 'nav.projects', delivered: false },
  { path: '/ontology', nav: true, labelKey: 'nav.ontology', delivered: false },
  { path: '/quality', nav: true, labelKey: 'nav.quality', delivered: false },
  { path: '/versions', nav: true, labelKey: 'nav.versions', delivered: false },
  { path: '/console', nav: true, labelKey: 'nav.console', delivered: false },
  { path: '/governance', nav: true, labelKey: 'nav.governance', delivered: false },
  // The debug entry (WP05): reachable through `#dev` or `/dev`, never listed.
  { path: '/dev', nav: false, devHash: true, labelKey: 'nav.dev', delivered: true, component: () => import('./dev/DevPage') },
];

/** Page path without the hash; unknown paths yield null. */
export function matchRoute(pathname: string): RouteEntry | null {
  const path = pathname.replace(/\/+$/, '') || '/';
  return routes.find((route) => route.path === path) ?? null;
}

/** The entries the navigation lists (the debug entry never is). */
export function navRoutes(): RouteEntry[] {
  return routes.filter((route) => route.nav);
}

export interface Location {
  pathname: string;
  hash: string;
  /** Value of `#state=…`, or null. The shell's reviewable states hang off it. */
  state: string | null;
}

export function readLocation(): Location {
  const hash = window.location.hash.replace(/^#/, '');
  const params = new URLSearchParams(hash);
  return { pathname: window.location.pathname, hash, state: params.get('state') };
}

/** The page path and `#state=`; re-renders on navigation. */
export function useLocation(): Location {
  const [location, setLocation] = useState<Location>(readLocation);
  useEffect(() => {
    const update = () => setLocation(readLocation());
    window.addEventListener('popstate', update);
    window.addEventListener('hashchange', update);
    return () => {
      window.removeEventListener('popstate', update);
      window.removeEventListener('hashchange', update);
    };
  }, []);
  return location;
}

/** Go to a page, optionally with a state hash. Never carries a key. */
export function navigate(path: string, state?: string | null): void {
  const hash = state ? `#state=${encodeURIComponent(state)}` : '';
  window.history.pushState(null, '', `${path}${hash}`);
  window.dispatchEvent(new PopStateEvent('popstate'));
}

/** A link that uses `navigate` (keeps the SPA from reloading). `after` runs once the in-app navigation happened. */
export function Link(props: {
  to: string;
  state?: string | null;
  className?: string;
  title?: string;
  label?: string;
  current?: boolean;
  after?: () => void;
  children: import('react').ReactNode;
}) {
  const { to, state, className, title, label, current, after, children } = props;
  return (
    <a
      href={`${to}${state ? `#state=${encodeURIComponent(state)}` : ''}`}
      className={className}
      title={title}
      aria-label={label}
      aria-current={current ? 'page' : undefined}
      onClick={(event) => {
        if (event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
          event.preventDefault();
          navigate(to, state);
          after?.();
        }
      }}
    >
      {children}
    </a>
  );
}
