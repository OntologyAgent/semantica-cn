// The one place protocol interaction happens (plan R-1). Every message the
// workbench feeds goes through a processor made here: protocol 1.0 set
// explicitly on both options, strict validation, and the error hooks attached
// in the constructor — before anything can be fed.
//
// Spelling follows the installed @a2ui/web_core 0.16.1 declarations:
// `ProtocolVersion` for 1.0 is the literal '1.0' (no `v`), the default is
// 'v0.9', and only `validationConfig.targetVersion` makes the processor refuse
// messages of another version (research.md R6).
import { Catalog, MessageProcessor } from '@a2ui/web_core';
import type { ActionListener, ComponentApi } from '@a2ui/web_core';
import { basicCatalog } from '@a2ui/web_core/catalogs/basic/v1';

import type { MergedCatalog } from '../../../scripts/support/a2ui-catalog.mjs';
import { createErrorChannel, type ErrorChannel } from './errors';
import { annotatedBasicCatalog } from './host';
import { createLocalFunctions, type LocalFunctionContext } from './functions';
import { createOutboundListener, type Transport } from './outbound';

export const PROTOCOL_VERSION = '1.0' as const;
export const BASIC_CATALOG_ID: string = basicCatalog.id;

export interface ProcessorOptions {
  onSurfaceCreated?: (surface: ReturnType<MessageProcessor['getSurface']>) => void;
  onSurfaceDeleted?: (surfaceId: string) => void;
  /** The action handler for every surface (upstream actions). */
  onAction?: ActionListener;
  /** Where upstream envelopes go; injectable (M0 has no upstream endpoint, WP20 adds one). */
  transport?: Transport;
  /** The merged domain catalog built in at compile time; its components must all be implemented. */
  domainCatalog?: MergedCatalog;
  /** Local functions need the interface language and the evidence navigation. */
  local: LocalFunctionContext;
  /** The Basic Catalog components the renderer implements; defaults to the registry's list. */
  basic?: readonly string[];
  /** Extra catalogs for tests only; never used by the app. */
  extraCatalogs?: Catalog<ComponentApi, any>[];
}

export interface A2uiProcessor {
  processor: MessageProcessor;
  errors: ErrorChannel;
  /** Feed a batch; returns the package's error envelopes for the UI to show. */
  feed: (batch: readonly unknown[]) => ReturnType<MessageProcessor['processMessagesWithErrors']>;
  dispose: () => void;
}

/** The domain catalog: the local functions now; WP11 adds its card implementations here. */
export function domainCatalog(local: LocalFunctionContext, _merged?: MergedCatalog): Catalog<ComponentApi, any> {
  // `_merged` is what the catalog declares; every declared component must have an
  // implementation by the time this is called (assertCatalogContract runs first).
  // No domain card is implemented in M0, so the component list is empty.
  return new Catalog(
    'https://semantica.dev/a2ui/ontology-workbench/v1',
    PROTOCOL_VERSION,
    [],
    createLocalFunctions(local),
  );
}

export function createProcessor(options: ProcessorOptions): A2uiProcessor {
  const errors = createErrorChannel();
  // The envelope needs the processor's capabilities; the processor needs the
  // listener at construction. The listener forwards through this closure,
  // which is complete before the factory returns.
  let forward: (message: unknown) => Promise<void> = async () => undefined;
  const processor = new MessageProcessor(
    [annotatedBasicCatalog(options.basic), domainCatalog(options.local, options.domainCatalog), ...(options.extraCatalogs ?? [])],
    options.onAction,
    {
      version: PROTOCOL_VERSION,
      validationConfig: {
        targetVersion: PROTOCOL_VERSION,
        allowUnknownElements: false,
        // The four v1.0 operations and nothing else: `surfaceUpdate`,
        // `beginStreamingUpdate` and every older spelling are refused by name.
        allowedMessages: ['createSurface', 'deleteSurface', 'updateComponents', 'updateDataModel'],
      },
      outboundListener: options.transport ? (message) => void forward(message) : undefined,
      errorHandler: (error) => {
        errors.record('processor', error.error);
      },
    },
  );
  if (options.transport) {
    forward = createOutboundListener({ processor, locale: options.local.locale, transport: options.transport });
  }
  // Hooks before anything is fed: the surface error callback is attached the
  // moment a surface exists (during processing, before React renders it).
  processor.onSurfaceCreated((surface) => {
    surface.onError.subscribe((payload) => {
      errors.record('surface', payload);
    });
    options.onSurfaceCreated?.(surface);
  });
  processor.onSurfaceDeleted((surfaceId) => options.onSurfaceDeleted?.(surfaceId));
  // Errors the processor routes to the group model (no surface, or a surface
  // that does not exist) belong to the surface channel as well.
  processor.model.onError.subscribe((payload) => {
    const surfaceId = (payload as { surfaceId?: string }).surfaceId;
    if (surfaceId === undefined || !processor.model.getSurface(surfaceId)) {
      errors.record('surface', payload as Parameters<typeof errors.record>[1]);
    }
  });
  return {
    processor,
    errors,
    feed: (batch) => processor.processMessagesWithErrors([...batch]),
    dispose: () => processor.dispose(),
  };
}
