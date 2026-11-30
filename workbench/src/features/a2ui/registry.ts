// The renderer's implementation manifest. `registry.json` is the machine-readable
// list (the Python consistency test reads it; the frontend tests assert it
// against what is actually loaded), this module is what it names.
//
// `basic` lists the Basic Catalog components the renderer provides through the
// installed `@a2ui/web_core` (annotated by the host with `data-a2ui-component`);
// listing them is what makes "remove one implementation" a real mutation in M0,
// where the domain catalog has no card yet. `components` names domain cards
// (none until WP11 appends them) and `functions` the local functions.
import { basicCatalog } from '@a2ui/web_core/catalogs/basic/v1';

import registryJson from './registry.json';
import type { MergedCatalog } from '../../../scripts/support/a2ui-catalog.mjs';
import { LOCAL_FUNCTION_NAMES } from './functions';

export interface Registry {
  basic: string[];
  components: string[];
  functions: string[];
}

export const registry: Registry = registryJson;

export type ContractErrorKey =
  | 'a2ui.error.missingImplementation'
  | 'a2ui.error.orphan'
  | 'a2ui.error.registryDisagrees'
  | 'a2ui.error.functionsDisagreement';

/** A broken catalog contract: a key into the language resources plus its parameters, so the page can say it in either language. */
export class A2uiContractError extends Error {
  readonly key: ContractErrorKey;
  readonly params: Record<string, unknown>;

  constructor(key: ContractErrorKey, params: Record<string, unknown> = {}) {
    super(`${key} ${JSON.stringify(params)}`);
    this.name = 'A2uiContractError';
    this.key = key;
    this.params = params;
  }
}

/** The registry's `basic` list must be exactly the installed package's Basic Catalog. */
export function assertRegistryMatchesPackage(): void {
  const installed = [...basicCatalog.components.keys()].sort();
  const listed = [...registry.basic].sort();
  const missing = installed.filter((name) => !listed.includes(name));
  const extra = listed.filter((name) => !installed.includes(name));
  if (missing.length || extra.length) {
    throw new A2uiContractError('a2ui.error.registryDisagrees', {
      missing: missing.join(', '),
      unknown: extra.join(', '),
    });
  }
  const loaded = [...LOCAL_FUNCTION_NAMES].sort();
  if (JSON.stringify(loaded) !== JSON.stringify([...registry.functions].sort())) {
    throw new A2uiContractError('a2ui.error.functionsDisagreement', {
      listed: registry.functions.join(', '),
      loaded: loaded.join(', '),
    });
  }
}

/**
 * Every component and function the merged catalog declares has an
 * implementation in the registry, or this throws (FR-073, R-14). Called at
 * initialization; the caller shows the error instead of rendering.
 */
export function assertCatalogImplemented(catalog: MergedCatalog, manifest: Registry = registry): void {
  const domain = new Set(manifest.components);
  const functions = new Set(manifest.functions);
  const missing = [
    ...catalog.components.filter((entry) => !domain.has(entry.name)).map((entry) => entry.name),
    ...catalog.functions.filter((entry) => !functions.has(entry.name)).map((entry) => entry.name),
  ];
  if (missing.length) {
    throw new A2uiContractError('a2ui.error.missingImplementation', { names: missing.join('、') });
  }
}

/** The symmetric check: nothing is implemented that the catalog does not declare. */
export function assertNoOrphans(catalog: MergedCatalog, manifest: Registry = registry): void {
  const declaredComponents = new Set(catalog.components.map((entry) => entry.name));
  const declaredFunctions = new Set(catalog.functions.map((entry) => entry.name));
  const orphans = [
    ...manifest.components.filter((name) => !declaredComponents.has(name)).map((name) => name),
    ...manifest.functions.filter((name) => !declaredFunctions.has(name)).map((name) => name),
  ];
  if (orphans.length) {
    throw new A2uiContractError('a2ui.error.orphan', { names: orphans.join('、') });
  }
}

/** All three checks, in the order the dev page reports them: the catalog against
 * the registry first (a missing implementation is the error the demo shows),
 * then orphans, then the registry against the installed package. */
export function assertCatalogContract(catalog: MergedCatalog, manifest: Registry = registry): void {
  assertCatalogImplemented(catalog, manifest);
  assertNoOrphans(catalog, manifest);
  assertRegistryMatchesPackage();
}

export type { MergedCatalog };
