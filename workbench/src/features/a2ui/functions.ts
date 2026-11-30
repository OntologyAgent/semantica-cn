// The catalog's local functions (contracts/a2ui-catalog.md §本地函数): they
// finish on the renderer at once and never go upstream. Their declarations
// live in `semantica/workbench/a2ui/catalog.json`; the schemas here must
// agree with them (the consistency test reads the registry, this file is the
// implementation the registry names).
import { createFunctionImplementation } from '@a2ui/web_core';
import { z } from 'zod';

export interface LocalFunctionContext {
  /** BCP 47 tag of the interface language (`locale` in the upstream envelope). */
  locale: string;
  /** Local navigation: back to the step that produced `ref` and open its evidence panel. */
  onOpenEvidence: (ref: string) => void;
  /** Clipboard; injectable so tests never touch the system clipboard. */
  copy?: (text: string) => Promise<void>;
}

const text = z.string();

/** `formatIri`: keep the local name (after the last `#` or `/`), shorten the middle of the rest. */
export function formatIri(iri: string, max = 48): string {
  if (!iri) return '';
  // The local name is what follows the last `#` or `/`; a trailing separator
  // means the last path segment is the name.
  const segments = iri.split(/[#/]/).filter(Boolean);
  const local = iri.includes('#') ? iri.slice(iri.lastIndexOf('#') + 1) : (segments[segments.length - 1] ?? iri);
  const cut = iri.slice(0, iri.length - local.length).length;
  const prefix = iri.slice(0, cut);
  const room = Math.max(0, max - local.length - 1);
  if (prefix.length <= room || room < 2) return room < 2 ? local : `${prefix}${local}`;
  const keep = Math.floor((room - 1) / 2);
  return `${prefix.slice(0, keep)}…${prefix.slice(prefix.length - keep)}${local}`;
}

/** `truncateMiddle`: keep head and tail, mark the cut with an ellipsis. */
export function truncateMiddle(value: string, max: number): string {
  if (max <= 0) return '';
  if (value.length <= max) return value;
  if (max === 1) return '…';
  const head = Math.ceil((max - 1) / 2);
  const tail = Math.floor((max - 1) / 2);
  return `${value.slice(0, head)}…${value.slice(value.length - tail)}`;
}

/** `formatTimestamp` in the interface language, through `Intl` only. */
export function formatTimestamp(iso: string, locale: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(date);
}

const BYTES = ['B', 'KB', 'MB', 'GB', 'TB'];

/** `formatBytes`: fixed one decimal from KB up, locale separators, true zero shown as 0 B. */
export function formatBytes(bytes: number, locale: string): string {
  const number = (value: number, digits: number) =>
    new Intl.NumberFormat(locale, { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);
  if (bytes === 0) return `0 ${BYTES[0]}`;
  if (!Number.isFinite(bytes) || bytes < 0) return '—';
  const exponent = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), BYTES.length - 1);
  const value = bytes / 1024 ** exponent;
  return `${number(value, exponent === 0 ? 0 : 1)} ${BYTES[exponent]}`;
}

/** The six functions as catalog entries; names and shapes mirror `catalog.json`. */
export function createLocalFunctions(context: LocalFunctionContext) {
  const copy = context.copy ?? ((value: string) => navigator.clipboard.writeText(value));
  return [
    createFunctionImplementation(
      {
        name: 'formatIri',
        returnType: 'string',
        description: 'Shortens an IRI for display (keeps the local name).',
        schema: z.object({ iri: text, max: z.number().optional() }),
      },
      (args) => formatIri(args.iri, args.max),
    ),
    createFunctionImplementation(
      {
        name: 'truncateMiddle',
        returnType: 'string',
        description: 'Truncates a string in the middle.',
        schema: z.object({ text, max: z.number() }),
      },
      (args) => truncateMiddle(args.text, args.max),
    ),
    createFunctionImplementation(
      {
        name: 'copyText',
        returnType: 'void',
        requiresUserActivation: true,
        description: 'Copies text to the clipboard.',
        schema: z.object({ text }),
      },
      (args) => {
        // Declared `void`: the copy is started, not awaited (the renderer's contract).
        void copy(args.text);
      },
    ),
    createFunctionImplementation(
      {
        name: 'formatTimestamp',
        returnType: 'string',
        description: 'Formats an ISO timestamp in the interface language.',
        schema: z.object({ iso: text }),
      },
      (args) => formatTimestamp(args.iso, context.locale),
    ),
    createFunctionImplementation(
      {
        name: 'formatBytes',
        returnType: 'string',
        description: 'Formats a byte count for people.',
        schema: z.object({ bytes: z.number() }),
      },
      (args) => formatBytes(args.bytes, context.locale),
    ),
    createFunctionImplementation(
      {
        name: 'openEvidence',
        returnType: 'void',
        requiresUserActivation: true,
        description: 'Local navigation to the evidence panel of an artifact.',
        schema: z.object({ ref: text }),
      },
      (args) => {
        context.onOpenEvidence(args.ref);
      },
    ),
  ];
}

export const LOCAL_FUNCTION_NAMES = [
  'copyText',
  'formatBytes',
  'formatIri',
  'formatTimestamp',
  'openEvidence',
  'truncateMiddle',
] as const;
