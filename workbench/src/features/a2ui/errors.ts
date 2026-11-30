// One error channel for both places the installed renderer reports problems
// (contracts/a2ui-catalog.md §目录契约的验证): the processor's `errorHandler`
// and every surface's `onError`. The channel is created before the processor
// and handed to it in its constructor, so no message can be fed before the
// hooks exist — the renderer never writes a console line or throws for a
// missing implementation, so this channel is the only place it shows up.

export type ErrorSource = 'processor' | 'surface';

export interface A2uiError {
  source: ErrorSource;
  /** The installed package's code: `VALIDATION_FAILED`, `INTEGRITY_ERROR`, `UNKNOWN_COMPONENT_TYPE`, … */
  code: string;
  message: string;
  surfaceId?: string;
  /** JSON Pointer into the offending message, when the package gives one. */
  path?: string;
  details?: unknown;
}

export interface ErrorChannel {
  record(source: ErrorSource, payload: A2uiErrorPayload): A2uiError;
  list(): readonly A2uiError[];
  /** Processor-channel count, surface-channel count, and their sum. */
  counts(): { processor: number; surface: number; total: number };
  subscribe(listener: () => void): () => void;
  reset(): void;
}

/** What the package hands the two callbacks (processor: the mapped body; surface: the payload). */
export interface A2uiErrorPayload {
  code: string;
  message: string;
  surfaceId?: string;
  path?: string;
  details?: unknown;
}

export function createErrorChannel(): ErrorChannel {
  const errors: A2uiError[] = [];
  const listeners = new Set<() => void>();
  const emit = () => {
    for (const listener of listeners) listener();
  };
  return {
    record(source, payload) {
      const error: A2uiError = {
        source,
        code: String(payload.code ?? 'UNKNOWN'),
        message: String(payload.message ?? ''),
        surfaceId: payload.surfaceId,
        path: payload.path,
        details: payload.details,
      };
      errors.push(error);
      emit();
      return error;
    },
    list: () => errors,
    counts: () => {
      const processor = errors.filter((error) => error.source === 'processor').length;
      const surface = errors.length - processor;
      return { processor, surface, total: errors.length };
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    reset: () => {
      errors.length = 0;
      emit();
    },
  };
}

// The installed package (0.16.1) rejects, under strict validation, a component
// whose type no catalog declares with exactly this message. The type is in no
// structured field, so it is read here; pinned by test, and the versions are
// pinned exactly, so a wording change cannot slip in.
const UNKNOWN_TYPE = /^Unknown component type '([^']+)' not found in catalog /;

/** The declared type an error is about, when it is a missing-implementation error. */
export function unknownTypeFrom(error: A2uiError): string | null {
  const match = UNKNOWN_TYPE.exec(error.message);
  return match ? match[1] : null;
}
