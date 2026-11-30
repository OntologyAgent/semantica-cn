// The upstream envelope (FR-078): whatever the renderer sends to the agent —
// an action, a function response, an error — carries the renderer's
// capabilities (with the interface `locale`) and, when there is one, its data
// model. The transport is injected: M0 has no upstream endpoint (WP20).
import type { MessageProcessor } from '@a2ui/web_core';

import { PROTOCOL_VERSION } from './processor';

export interface UpstreamEnvelope {
  message: unknown;
  a2uiRendererCapabilities: Record<string, unknown> & { locale: string };
  a2uiRendererDataModel?: Record<string, unknown>;
}

export type Transport = (envelope: UpstreamEnvelope) => void | Promise<void>;

/** A transport that records envelopes; for tests and for the `#dev` page. */
export function recordingTransport(): { send: Transport; envelopes: UpstreamEnvelope[] } {
  const envelopes: UpstreamEnvelope[] = [];
  return { envelopes, send: (envelope) => void envelopes.push(envelope) };
}

export function createOutboundListener(options: {
  processor: MessageProcessor;
  locale: string;
  transport: Transport;
}): (message: unknown) => Promise<void> {
  return async (message) => {
    const capabilities = options.processor.getRendererCapabilities({ versions: [PROTOCOL_VERSION] }) as Record<
      string,
      unknown
    >;
    const dataModel = options.processor.getRendererDataModel(PROTOCOL_VERSION);
    const envelope: UpstreamEnvelope = {
      message,
      a2uiRendererCapabilities: { ...capabilities, locale: options.locale },
      ...(dataModel && Object.keys(dataModel).length ? { a2uiRendererDataModel: dataModel } : {}),
    };
    await options.transport(envelope);
  };
}
