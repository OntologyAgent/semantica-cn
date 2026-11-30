// The host around the installed React renderer. Three jobs the renderer does
// not do for us (contracts/a2ui-catalog.md §目录契约的验证):
//   * attach every surface's error callback before the surface renders;
//   * mark every component with `data-a2ui-component="<name>"` — the renderer
//     emits no type annotation of its own;
//   * show a component that is declared but not implemented as a readable
//     `data-a2ui-unknown="<type>"` placeholder — the renderer renders nothing
//     for it and says nothing (verified on @a2ui/react 0.16.1).
//
// Two facts about the installed renderer that later packages must know:
//   * its Basic Catalog elements render in the light DOM (no shadow roots);
//     their styles come from sheets the package adopts on `document`, and
//     only Text/Row/Column/Button/TextField are tagged `a2ui-basic-*` (the
//     rest are `a2ui-<name>`, e.g. `a2ui-card`, `a2ui-divider`);
//   * the Markdown renderer is MODULE-GLOBAL: `A2uiSurface` sets it through
//     `setMarkdownRenderer` and never restores it on unmount, so one page has
//     exactly one policy — the last mounted host's. Rule: mount surfaces only
//     through `A2uiHost`, and never two hosts with different policies.
import { cloneElement, useCallback, useEffect, useMemo, useState, type ReactElement, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';

import { Catalog } from '@a2ui/web_core';
import type { ComponentApi, SurfaceModel } from '@a2ui/web_core';
import { basicCatalog } from '@a2ui/web_core/catalogs/basic/v1';
import { A2uiSurface, MarkdownContext } from '@a2ui/react';

import { copyText, type Clipboard } from './clipboard';
import { unknownTypeFrom, type A2uiError, type ErrorChannel } from './errors';
import { createMarkdownPolicy } from './markdown';

type AnyCatalog = Catalog<ComponentApi, any>;
type AnySurface = SurfaceModel<any>;

type BasicEntry = ComponentApi & { element: CustomElementConstructor; tagName: string };

// One annotated class per Basic Catalog component, for the life of the page:
// a custom-element tag can be defined once, and two catalogs that share a tag
// must hand the registry the same constructor.
const elementClasses = new Map<string, CustomElementConstructor>();

function annotatedElement(name: string, entry: BasicEntry): CustomElementConstructor {
  const cached = elementClasses.get(name);
  if (cached) return cached;
  const Original = entry.element as new () => HTMLElement & { connectedCallback(): void };
  class Annotated extends Original {
    connectedCallback() {
      super.connectedCallback();
      this.setAttribute('data-a2ui-component', name);
    }
  }
  elementClasses.set(name, Annotated);
  return Annotated;
}

let defaultCatalog: AnyCatalog | null = null;

/**
 * The official Basic Catalog with every element wrapped so the rendered
 * element carries `data-a2ui-component`. Same id and version, same tag names
 * (the catalog's own styles select by tag), so `createSurface.catalogId` is
 * unchanged; a subclass sets the attribute when the element connects.
 *
 * `names` narrows the catalog to those components — what the registry says the
 * renderer implements; a message naming any other one is then refused.
 */
export function annotatedBasicCatalog(names?: readonly string[]): AnyCatalog {
  if (!names) {
    if (!defaultCatalog) defaultCatalog = build([...basicCatalog.components.keys()]);
    return defaultCatalog;
  }
  return build(names);
}

function build(names: readonly string[]): AnyCatalog {
  const entries = names.map((name) => {
    const entry = basicCatalog.components.get(name) as BasicEntry | undefined;
    if (!entry) throw new Error(`annotatedBasicCatalog: '${name}' is not in the installed Basic Catalog`);
    return { ...entry, tagName: entry.tagName, element: annotatedElement(name, entry) };
  });
  return new Catalog(basicCatalog.id, basicCatalog.protocolVersion, entries as any, [
    ...basicCatalog.functions.values(),
  ]) as AnyCatalog;
}

/**
 * Wrap a React implementation so its root element carries
 * `data-a2ui-component="<name>"`. The implementation's `view` is a function
 * component (the installed renderer's contract); it is called so the element
 * it returns — not the component itself — gets the attribute.
 */
export function withComponentAnnotation<Props extends object>(
  name: string,
  View: (props: Props) => ReactNode,
): (props: Props) => ReactNode {
  return function Annotated(props: Props) {
    return annotateNode(name, View(props));
  };
}

export function annotateNode(name: string, node: ReactNode): ReactNode {
  if (node !== null && node !== undefined && typeof node === 'object' && 'type' in node && 'props' in node) {
    return cloneElement(node as ReactElement<Record<string, unknown>>, { 'data-a2ui-component': name });
  }
  return <span data-a2ui-component={name}>{node}</span>;
}

/** The readable placeholder for a component the renderer does not implement. */
export function UnknownComponent({ type, message }: { type: string; message?: string }) {
  const { t } = useTranslation();
  return (
    <div className="a2ui-unknown" data-a2ui-unknown={type} role="alert">
      <p className="a2ui-unknown__title">{t('a2ui.unknownComponent', { type })}</p>
      {message && <p className="a2ui-unknown__detail">{message}</p>}
    </div>
  );
}

/** Components registered on the surface whose type no catalog of the surface declares. */
export function unresolvableTypes(surface: AnySurface): string[] {
  const catalogs: AnyCatalog[] = [];
  if (surface.defaultCatalog) catalogs.push(surface.defaultCatalog);
  for (const catalog of surface.availableCatalogs?.values() ?? []) catalogs.push(catalog);
  const known = new Set(catalogs.flatMap((catalog) => [...catalog.components.keys()]));
  const types = new Set<string>();
  for (const model of surface.componentsModel.componentsMap.values()) {
    if (!known.has(model.type)) types.add(model.type);
  }
  return [...types].sort();
}

/** Which components of this surface to show as unknown: from errors (strict validation rejects the whole message) and from the registry scan (relaxed). */
export function unknownComponents(surface: AnySurface, errors: readonly A2uiError[]): { type: string; error?: A2uiError }[] {
  const byType = new Map<string, A2uiError | undefined>();
  for (const error of errors) {
    if (error.surfaceId !== surface.id) continue;
    const type = unknownTypeFrom(error);
    if (type !== null && !byType.has(type)) byType.set(type, error);
  }
  for (const type of unresolvableTypes(surface)) if (!byType.has(type)) byType.set(type, undefined);
  return [...byType.entries()].map(([type, error]) => ({ type, error }));
}

interface SurfaceHostProps {
  surface: AnySurface;
  channel: ErrorChannel;
  policy: ReturnType<typeof createMarkdownPolicy>;
}

/**
 * The delegated copy handling for every `[data-a2ui-copy]` button the Markdown
 * policy renders — shared by the surface host and the dev page's sample, so
 * neither can ship a button that does nothing. Marks the button
 * `data-a2ui-copied` for 1.5 s after a successful copy.
 */
export async function copyFrom(target: EventTarget | null, clipboard: Clipboard): Promise<boolean> {
  const button = (target as Element | null)?.closest<HTMLElement>('[data-a2ui-copy]');
  if (!button) return false;
  const done = await copyText(button.dataset.a2uiCopy ?? '', clipboard);
  if (done) {
    button.setAttribute('data-a2ui-copied', 'true');
    window.setTimeout(() => button.removeAttribute('data-a2ui-copied'), 1500);
  }
  return done;
}

interface MarkdownPolicyLike {
  copy: Clipboard;
}

/** Sanitized HTML from the Markdown policy, with its copy buttons wired. */
export function PolicyHtml({
  html,
  policy,
  ...rest
}: { html: string; policy: MarkdownPolicyLike } & Omit<React.HTMLAttributes<HTMLDivElement>, 'dangerouslySetInnerHTML'>) {
  const onCopy = useCallback((event: React.MouseEvent<HTMLDivElement>) => void copyFrom(event.target, policy.copy), [policy]);
  return <div onClick={onCopy} dangerouslySetInnerHTML={{ __html: html }} {...rest} />;
}

function SurfaceHost({ surface, channel, policy }: SurfaceHostProps) {
  const { t } = useTranslation();
  const [, redraw] = useState(0);
  useEffect(() => channel.subscribe(() => redraw((n) => n + 1)), [channel]);
  const unknowns = unknownComponents(surface, channel.list());
  // The renderer's contract is an HTML string in a promise; the policy is sync.
  const renderMarkdown = useCallback(async (markdown: string) => policy.render(markdown), [policy]);
  const onCopy = useCallback((event: React.MouseEvent<HTMLDivElement>) => void copyFrom(event.target, policy.copy), [policy]);

  return (
    <div className="a2ui-surface" data-a2ui-surface={surface.id} onClick={onCopy}>
      <MarkdownContext.Provider value={renderMarkdown}>
        <A2uiSurface surface={surface} />
      </MarkdownContext.Provider>
      {unknowns.map(({ type, error }) => (
        <UnknownComponent key={type} type={type} message={error?.message ?? t('a2ui.unknownRelaxed')} />
      ))}
    </div>
  );
}

export interface A2uiHostProps {
  processor: {
    model: { surfacesMap: ReadonlyMap<string, AnySurface> };
    onSurfaceCreated: (handler: (surface: AnySurface) => void) => { unsubscribe(): void };
    onSurfaceDeleted: (handler: (id: string) => void) => { unsubscribe(): void };
  };
  channel: ErrorChannel;
  /** Label of the copy button the Markdown policy renders next to non-navigable links. */
  copyLabel: string;
  /** Hosts that may render as navigable links; empty by default (contracts/a2ui-catalog.md). */
  linkHostAllowlist?: readonly string[];
  /** Clipboard; injectable so tests never touch the system clipboard. */
  copy?: (text: string) => Promise<void>;
}

/** Every surface of the processor, rendered with the error callbacks and annotations in place. */
export function A2uiHost({ processor, channel, copyLabel, linkHostAllowlist = [], copy }: A2uiHostProps) {
  const [surfaces, setSurfaces] = useState<AnySurface[]>(() => [...processor.model.surfacesMap.values()]);
  useEffect(() => {
    const sync = () => setSurfaces([...processor.model.surfacesMap.values()]);
    const created = processor.onSurfaceCreated(sync);
    const deleted = processor.onSurfaceDeleted(sync);
    return () => {
      created.unsubscribe();
      deleted.unsubscribe();
    };
  }, [processor]);
  const policy = useMemo(
    () => createMarkdownPolicy({ copyLabel, linkHostAllowlist, copy }),
    [copyLabel, linkHostAllowlist, copy],
  );
  return (
    <div className="a2ui-host">
      {surfaces.map((surface) => (
        <SurfaceHost key={surface.id} surface={surface} channel={channel} policy={policy} />
      ))}
    </div>
  );
}
